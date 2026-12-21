package com.example.shortener;

import com.github.benmanes.caffeine.cache.Caffeine;
import org.junit.jupiter.api.Test;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.cache.caffeine.CaffeineCache;
import org.springframework.cache.caffeine.CaffeineCacheManager;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.*;

class UrlServiceBrownfieldTest {
    @Test
    void cacheHitAvoidsRepeatedRepositoryLookup() {
        ShortUrlRepository repository = mock(ShortUrlRepository.class);
        JdbcTemplate jdbc = new JdbcTemplate();
        CaffeineCacheManager cacheManager = new CaffeineCacheManager("redirectUrls");
        cacheManager.setCaffeine(Caffeine.newBuilder());
        ShortUrl url = new ShortUrl("cache_hit", "https://example.com", null, null);
        ReflectionTestUtils.setField(url, "id", 1L);
        when(repository.findByShortCode("cache_hit")).thenReturn(Optional.of(url));
        ShortUrlRepository.RedirectState state = mock(ShortUrlRepository.RedirectState.class);
        when(state.getId()).thenReturn(1L);
        when(state.getOriginalUrl()).thenReturn("https://example.com");
        when(state.getActive()).thenReturn(true);
        when(repository.findRedirectState("cache_hit")).thenReturn(Optional.of(state));

        UrlService service = new UrlService(repository, cacheManager, jdbc);
        ReflectionTestUtils.setField(service, "baseUrl", "http://localhost:8080");

        service.get("cache_hit");
        service.get("cache_hit");

        verify(repository, times(1)).findByShortCode("cache_hit");
        verify(repository).findRedirectState("cache_hit");
    }

    @Test
    void cacheFailureFallsBackToDatabase() {
        ShortUrlRepository repository = mock(ShortUrlRepository.class);
        JdbcTemplate jdbc = new JdbcTemplate() {
            @Override
            public int update(String sql, Object... args) {
                return 1;
            }
        };
        CacheManager cacheManager = mock(CacheManager.class);
        Cache cache = mock(Cache.class);
        ShortUrl url = new ShortUrl("fallback", "https://example.com", null, null);
        when(cacheManager.getCache("redirectUrls")).thenReturn(cache);
        when(cache.get("fallback", ShortUrl.class)).thenThrow(new IllegalStateException("cache unavailable"));
        when(repository.findByShortCode("fallback")).thenReturn(Optional.of(url));

        UrlService service = new UrlService(repository, cacheManager, jdbc);

        assertThat(service.lookupForRedirect("fallback", null, null, null).getShortCode()).isEqualTo("fallback");
        verify(repository).findByShortCode("fallback");
    }

    @Test
    void databaseFailureDoesNotServeAnUnvalidatedCachedUrl() {
        ShortUrlRepository repository = mock(ShortUrlRepository.class);
        CacheManager cacheManager = mock(CacheManager.class);
        Cache cache = mock(Cache.class);
        ShortUrl url = new ShortUrl("cached", "https://example.com", null, null);
        when(cacheManager.getCache("redirectUrls")).thenReturn(cache);
        when(cache.get("cached", ShortUrl.class)).thenReturn(url);
        when(repository.findRedirectState("cached"))
            .thenThrow(new IllegalStateException("database unavailable"));

        UrlService service = new UrlService(repository, cacheManager, new JdbcTemplate());

        assertThatThrownBy(() -> service.lookupForRedirect("cached", null, null, null))
            .isInstanceOf(IllegalStateException.class)
            .hasMessage("database unavailable");
    }

    @Test
    void cacheWriteFailureStillReturnsDatabaseResult() {
        ShortUrlRepository repository = mock(ShortUrlRepository.class);
        CacheManager cacheManager = mock(CacheManager.class);
        Cache cache = mock(Cache.class);
        ShortUrl url = new ShortUrl("write_failure", "https://example.com", null, null);
        when(cacheManager.getCache("redirectUrls")).thenReturn(cache);
        when(repository.findByShortCode("write_failure")).thenReturn(Optional.of(url));
        doThrow(new IllegalStateException("cache unavailable")).when(cache).put("write_failure", url);

        UrlService service = new UrlService(repository, cacheManager, new JdbcTemplate());

        assertThat(service.lookupForRedirect("write_failure", null, null, null)).isSameAs(url);
    }

    @Test
    void configuredCacheExpiresEntriesAndEnforcesSize() {
        CacheConfig expirationConfig = new CacheConfig();
        ReflectionTestUtils.setField(expirationConfig, "ttlSeconds", 0L);
        ReflectionTestUtils.setField(expirationConfig, "maximumSize", 10L);
        Cache expiringCache = expirationConfig.cacheManager().getCache("redirectUrls");
        expiringCache.put("expired", "value");
        assertThat(expiringCache.get("expired")).isNull();

        CacheConfig sizeConfig = new CacheConfig();
        ReflectionTestUtils.setField(sizeConfig, "ttlSeconds", 60L);
        ReflectionTestUtils.setField(sizeConfig, "maximumSize", 1L);
        CaffeineCache boundedCache = (CaffeineCache) sizeConfig.cacheManager().getCache("redirectUrls");
        boundedCache.put("first", "value");
        boundedCache.put("second", "value");
        boundedCache.getNativeCache().cleanUp();
        assertThat(boundedCache.getNativeCache().estimatedSize()).isLessThanOrEqualTo(1);
    }
}
