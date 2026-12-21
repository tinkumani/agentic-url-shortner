package com.example.shortener;

import com.github.benmanes.caffeine.cache.Caffeine;
import org.junit.jupiter.api.Test;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.cache.caffeine.CaffeineCacheManager;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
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

        UrlService service = new UrlService(repository, cacheManager, jdbc);
        ReflectionTestUtils.setField(service, "baseUrl", "http://localhost:8080");

        service.get("cache_hit");
        service.get("cache_hit");

        verify(repository, times(1)).findByShortCode("cache_hit");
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
}
