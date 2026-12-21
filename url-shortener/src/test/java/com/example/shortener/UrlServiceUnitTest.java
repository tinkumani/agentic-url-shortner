package com.example.shortener;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.cache.CacheManager;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.util.ReflectionTestUtils;

import java.time.Instant;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class UrlServiceUnitTest {
    private ShortUrlRepository repository;
    private UrlService service;

    @BeforeEach
    void setUp() {
        repository = mock(ShortUrlRepository.class);
        CacheManager cacheManager = mock(CacheManager.class);
        service = new UrlService(repository, cacheManager, new JdbcTemplate());
        ReflectionTestUtils.setField(service, "baseUrl", "http://localhost:8080");
    }

    @Test
    void createRejectsNonHttpScheme() {
        CreateUrlRequest request = new CreateUrlRequest("ftp://example.com/file", null, null);

        assertThatThrownBy(() -> service.create(request, null))
            .isInstanceOf(BadRequestException.class)
            .hasMessage("Only http and https URLs are allowed");
    }

    @Test
    void createRejectsAlreadyElapsedExpiration() {
        CreateUrlRequest request = new CreateUrlRequest(
            "https://example.com", null, Instant.now().minusSeconds(1));

        assertThatThrownBy(() -> service.create(request, null))
            .isInstanceOf(BadRequestException.class)
            .hasMessage("expiresAt must be in the future");
    }

    @Test
    void createRejectsReservedCustomAlias() {
        when(repository.existsByShortCode("reserved_alias")).thenReturn(true);
        CreateUrlRequest request = new CreateUrlRequest(
            "https://example.com", "reserved_alias", null);

        assertThatThrownBy(() -> service.create(request, null))
            .isInstanceOf(ConflictException.class)
            .hasMessage("Custom alias is invalid or already in use");
    }
}
