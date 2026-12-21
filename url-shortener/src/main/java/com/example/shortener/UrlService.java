package com.example.shortener;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.net.URI;
import java.security.SecureRandom;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Optional;
import java.util.Objects;

@Service
public class UrlService {
    private static final Logger log = LoggerFactory.getLogger(UrlService.class);
    private static final String ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789";
    private final ShortUrlRepository repository;
    private final CacheManager cacheManager;
    private final JdbcTemplate jdbc;
    private final SecureRandom random = new SecureRandom();
    @Value("${app.base-url:http://localhost:8080}") private String baseUrl;
    @Value("${app.analytics.enabled:true}") private boolean analyticsEnabled;

    public UrlService(ShortUrlRepository repository, CacheManager cacheManager, JdbcTemplate jdbc) {
        this.repository = repository;
        this.cacheManager = cacheManager;
        this.jdbc = jdbc;
    }

    @Transactional
    public ShortUrlResponse create(CreateUrlRequest request, String idempotencyKey) {
        if (idempotencyKey != null) {
            Optional<ShortUrl> existing = repository.findByIdempotencyKey(idempotencyKey);
            if (existing.isPresent()) {
                ShortUrl url = existing.get();
                boolean requestedCustomAlias = request.customAlias() != null && !request.customAlias().isBlank();
                boolean sameRequest = url.getOriginalUrl().equals(request.originalUrl())
                    && java.util.Objects.equals(url.getExpiresAt(), request.expiresAt())
                    && url.isCustomAliasRequested() == requestedCustomAlias
                    && (!requestedCustomAlias || url.getShortCode().equals(request.customAlias().trim()));
                if (!sameRequest) {
                    throw new ConflictException("Idempotency key was already used with a different request");
                }
                return toResponse(url);
            }
        }
        validateUrl(request.originalUrl());
        if (request.expiresAt() != null && !request.expiresAt().isAfter(Instant.now()))
            throw new BadRequestException("expiresAt must be in the future");
        String code = request.customAlias();
        if (code != null && !code.isBlank()) {
            code = code.trim();
            if (!code.matches("[A-Za-z0-9_-]{3,64}") || repository.existsByShortCode(code))
                throw new ConflictException("Custom alias is invalid or already in use");
        } else {
            code = generateUniqueCode();
        }
        ShortUrl created = new ShortUrl(code, request.originalUrl(), request.expiresAt(), idempotencyKey,
            request.customAlias() != null && !request.customAlias().isBlank());
        try { created = repository.saveAndFlush(created); }
        catch (DataIntegrityViolationException ex) { throw new ConflictException("Short code collision"); }
        return toResponse(created);
    }

    public ShortUrlResponse get(String code) {
        ShortUrl url = getActive(code);
        return toResponse(url);
    }

    @Transactional
    public ShortUrl lookupForRedirect(String code, String referrer, String userAgent, String correlationId) {
        ShortUrl url = getActive(code);
        if (analyticsEnabled) {
            recordClick(url, referrer, userAgent, correlationId);
        }
        return url;
    }

    @Transactional
    void recordClick(ShortUrl url, String referrer, String userAgent, String correlationId) {
        jdbc.update("""
            INSERT INTO click_events(short_url_id, clicked_at, referrer, user_agent, correlation_id)
            VALUES (?, ?, ?, ?, ?)
            """, url.getId(), Instant.now(), truncate(referrer, 2048), truncate(userAgent, 1024), truncate(correlationId, 64));
        jdbc.update("""
            MERGE INTO daily_analytics(short_url_id, analytics_date, click_count)
            KEY(short_url_id, analytics_date)
            VALUES (?, ?, COALESCE((SELECT d.click_count FROM daily_analytics d
                WHERE d.short_url_id=? AND d.analytics_date=?), 0) + 1)
            """, url.getId(), java.sql.Date.valueOf(LocalDate.now(ZoneOffset.UTC)),
                url.getId(), java.sql.Date.valueOf(LocalDate.now(ZoneOffset.UTC)));
    }

    public Map<String, Object> analytics(String code) {
        ShortUrl url = getActive(code);
        Long total = jdbc.queryForObject("SELECT COUNT(*) FROM click_events WHERE short_url_id=?", Long.class, url.getId());
        List<Map<String, Object>> daily = jdbc.queryForList("""
            SELECT analytics_date, click_count FROM daily_analytics
            WHERE short_url_id=? ORDER BY analytics_date
            """, url.getId());
        Map<String, Object> byDate = new LinkedHashMap<>();
        for (Map<String, Object> row : daily) byDate.put(String.valueOf(row.get("ANALYTICS_DATE")), row.get("CLICK_COUNT"));
        Map<String, Object> referrers = distribution(
            "SELECT COALESCE(referrer, '(none)'), COUNT(*) FROM click_events WHERE short_url_id=? GROUP BY referrer ORDER BY COUNT(*) DESC",
            url.getId());
        Map<String, Object> userAgents = distribution(
            "SELECT CASE WHEN COALESCE(user_agent, '') = '' THEN '(none)' WHEN LOWER(user_agent) LIKE '%mobile%' THEN 'mobile' ELSE 'desktop/other' END, COUNT(*) FROM click_events WHERE short_url_id=? GROUP BY 1 ORDER BY COUNT(*) DESC",
            url.getId());
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("totalClicks", total == null ? 0 : total);
        result.put("clicksByDate", byDate);
        result.put("referrerDistribution", referrers);
        result.put("userAgentDistribution", userAgents);
        result.put("countryCodeBreakdown", Map.of());
        return result;
    }

    private Map<String, Object> distribution(String sql, Long urlId) {
        Map<String, Object> result = new LinkedHashMap<>();
        for (Map<String, Object> row : jdbc.queryForList(sql, urlId)) {
            Object key = row.values().stream().findFirst().orElse("(unknown)");
            Object count = row.values().stream().skip(1).findFirst().orElse(0);
            result.put(String.valueOf(key), count);
        }
        return result;
    }

    private String truncate(String value, int length) {
        if (value == null) return null;
        return value.length() <= length ? value : value.substring(0, length);
    }

    @Transactional
    public void deactivate(String code) {
        ShortUrl url = repository.findByShortCode(code).orElseThrow(NotFoundException::new);
        requireActive(url);
        url.deactivate();
        repository.save(url);
        evict(code);
    }

    private ShortUrl getActive(String code) {
        ShortUrl url = findForRedirect(code);
        requireActive(url);
        return url;
    }

    private void requireActive(ShortUrl url) {
        if (url.isExpired(Instant.now())) throw new GoneException();
        if (!url.isActive()) throw new GoneException();
    }

    private ShortUrl findForRedirect(String code) {
        Cache cache = redirectCache();
        if (cache != null) {
            ShortUrl cached;
            try {
                cached = cache.get(code, ShortUrl.class);
            } catch (RuntimeException ex) {
                log.warn("Redirect cache read failed; falling back to the database", ex);
                return repository.findByShortCode(code).orElseThrow(NotFoundException::new);
            }
            if (cached != null) {
                ShortUrlRepository.RedirectState state = repository.findRedirectState(code)
                    .orElseThrow(NotFoundException::new);
                if (!state.getActive()
                    || (state.getExpiresAt() != null && !state.getExpiresAt().isAfter(Instant.now()))) {
                    throw new GoneException();
                }
                if (Objects.equals(state.getId(), cached.getId())
                    && Objects.equals(state.getOriginalUrl(), cached.getOriginalUrl())
                    && Objects.equals(state.getExpiresAt(), cached.getExpiresAt())
                    && cached.isActive()) {
                    return cached;
                }
            }
        }
        ShortUrl loaded = repository.findByShortCode(code).orElseThrow(NotFoundException::new);
        if (cache != null) {
            try {
                cache.put(code, loaded);
            } catch (RuntimeException ex) {
                log.warn("Redirect cache write failed; using the database result", ex);
            }
        }
        return loaded;
    }

    private Cache redirectCache() {
        try {
            return cacheManager.getCache("redirectUrls");
        } catch (RuntimeException ex) {
            log.warn("Redirect cache unavailable; using the database", ex);
            return null;
        }
    }

    private void evict(String code) {
        Cache cache = redirectCache();
        if (cache != null) {
            try {
                cache.evict(code);
            } catch (RuntimeException ex) {
                log.warn("Redirect cache eviction failed; cached entries will be revalidated", ex);
            }
        }
    }

    private void validateUrl(String value) {
        try {
            URI uri = URI.create(value);
            String scheme = uri.getScheme() == null ? "" : uri.getScheme().toLowerCase(Locale.ROOT);
            if (!("http".equals(scheme) || "https".equals(scheme)) || uri.getHost() == null)
                throw new BadRequestException("Only http and https URLs are allowed");
        } catch (IllegalArgumentException ex) {
            throw new BadRequestException("Invalid URL");
        }
    }

    private String generateUniqueCode() {
        for (int attempt = 0; attempt < 10; attempt++) {
            StringBuilder code = new StringBuilder();
            for (int i = 0; i < 7; i++) code.append(ALPHABET.charAt(random.nextInt(ALPHABET.length())));
            if (!repository.existsByShortCode(code.toString())) return code.toString();
        }
        throw new ConflictException("Unable to allocate short code");
    }

    private ShortUrlResponse toResponse(ShortUrl url) {
        return new ShortUrlResponse(url.getId(), url.getShortCode(), baseUrl.replaceAll("/$", "") + "/" + url.getShortCode(),
            url.getOriginalUrl(), url.getCreatedAt(), url.getExpiresAt());
    }
}
