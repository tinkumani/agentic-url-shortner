package com.example.shortener;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.cache.caffeine.CaffeineCacheManager;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;

import java.util.Map;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(webEnvironment=SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("test")
@AutoConfigureMockMvc
class UrlShortenerIntegrationTest {
    @Autowired TestRestTemplate rest;
    @Autowired MockMvc mockMvc;
    @Autowired ShortUrlRepository repository;
    @Autowired JdbcTemplate jdbc;

    @Test
    void createAndRetrieveUrl() {
        CreateUrlRequest request = new CreateUrlRequest("https://example.com/path", "test_alias", null);
        ResponseEntity<ShortUrlResponse> created = rest.postForEntity("/api/v1/urls", request, ShortUrlResponse.class);
        assertThat(created.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        assertThat(created.getBody()).isNotNull();
        ResponseEntity<ShortUrlResponse> details = rest.getForEntity("/api/v1/urls/" + created.getBody().shortCode(), ShortUrlResponse.class);
        assertThat(details.getStatusCode()).isEqualTo(HttpStatus.OK);
    }

    @Test
    void rejectsUnsafeScheme() {
        CreateUrlRequest request = new CreateUrlRequest("javascript:alert(1)", null, null);
        ResponseEntity<String> response = rest.postForEntity("/api/v1/urls", request, String.class);
        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.BAD_REQUEST);
    }

    @Test
    void unknownCodeReturnsNotFound() {
        ResponseEntity<String> response = rest.getForEntity("/api/v1/urls/unknown-code", String.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND);
    }

    @Test
    void redirectReturnsConfiguredLocationAndFoundStatus() throws Exception {
        repository.saveAndFlush(new ShortUrl(
            "location_alias", "https://example.com/location-target", null, null));

        mockMvc.perform(get("/location_alias"))
            .andExpect(status().isFound())
            .andExpect(header().string("Location", "https://example.com/location-target"));
    }

    @Test
    void redirectAndDeactivationInvalidateCache() throws Exception {
        CreateUrlRequest request = new CreateUrlRequest("https://example.com/cache-test", "cache_alias", null);
        ResponseEntity<ShortUrlResponse> created = rest.postForEntity("/api/v1/urls", request, ShortUrlResponse.class);
        assertThat(created.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        String code = created.getBody().shortCode();

        mockMvc.perform(get("/" + code)
                .header("Referer", "https://referrer.example/path")
                .header("User-Agent", "Mobile integration-test"))
            .andExpect(status().isFound());
        mockMvc.perform(get("/" + code)
                .header("Referer", "https://referrer.example/path")
                .header("User-Agent", "Mobile integration-test"))
            .andExpect(status().isFound());
        ResponseEntity<Map> analytics = rest.getForEntity("/api/v1/urls/" + code + "/analytics", Map.class);
        assertThat(analytics.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(((Number) analytics.getBody().get("totalClicks")).longValue()).isEqualTo(2);
        Map clicksByDate = (Map) analytics.getBody().get("clicksByDate");
        assertThat(clicksByDate.values().stream().mapToLong(value -> ((Number) value).longValue()).sum())
            .isEqualTo(2);
        assertThat(((Map) analytics.getBody().get("referrerDistribution"))
            .get("https://referrer.example/path")).isEqualTo(2);
        assertThat(((Map) analytics.getBody().get("userAgentDistribution")).get("mobile")).isEqualTo(2);

        rest.delete("/api/v1/urls/" + code);
        mockMvc.perform(get("/" + code)).andExpect(status().isGone());
    }

    @Test
    void cachedRedirectObservesDeactivationCommittedOutsideThisInstance() throws Exception {
        ShortUrl url = repository.saveAndFlush(new ShortUrl(
            "externally_disabled", "https://example.com/external", null, null));

        mockMvc.perform(get("/externally_disabled")).andExpect(status().isFound());
        jdbc.update("UPDATE short_urls SET is_active = FALSE WHERE id = ?", url.getId());

        mockMvc.perform(get("/externally_disabled")).andExpect(status().isGone());
        assertThat(jdbc.queryForObject(
            "SELECT COUNT(*) FROM click_events WHERE short_url_id = ?", Long.class, url.getId()))
            .isEqualTo(1L);
    }

    @Test
    void deactivationThroughAnotherServiceInvalidatesCachedRedirect() throws Exception {
        repository.saveAndFlush(new ShortUrl(
            "separate_instance", "https://example.com/separate", null, null));
        UrlService otherInstance = new UrlService(
            repository, new CaffeineCacheManager("redirectUrls"), jdbc);

        mockMvc.perform(get("/separate_instance")).andExpect(status().isFound());
        otherInstance.deactivate("separate_instance");

        mockMvc.perform(get("/separate_instance")).andExpect(status().isGone());
    }

    @Test
    void cachedRedirectObservesExpirationChangedOutsideThisInstance() throws Exception {
        ShortUrl url = repository.saveAndFlush(new ShortUrl(
            "externally_expired", "https://example.com/external-expiry", null, null));

        mockMvc.perform(get("/externally_expired")).andExpect(status().isFound());
        jdbc.update("UPDATE short_urls SET expires_at = ? WHERE id = ?",
            java.sql.Timestamp.from(Instant.now().minusSeconds(10)), url.getId());

        mockMvc.perform(get("/externally_expired")).andExpect(status().isGone());
    }

    @Test
    void cachedRedirectRefreshesChangedDestination() throws Exception {
        ShortUrl url = repository.saveAndFlush(new ShortUrl(
            "externally_updated", "https://example.com/old", null, null));

        mockMvc.perform(get("/externally_updated"))
            .andExpect(header().string("Location", "https://example.com/old"));
        jdbc.update("UPDATE short_urls SET original_url = ? WHERE id = ?",
            "https://example.com/new", url.getId());

        mockMvc.perform(get("/externally_updated"))
            .andExpect(status().isFound())
            .andExpect(header().string("Location", "https://example.com/new"));
    }

    @Test
    void expirationReturnsGoneAfterCachedRedirect() throws Exception {
        CreateUrlRequest request = new CreateUrlRequest("https://example.com/expiring",
            "expiring_alias", java.time.Instant.now().plusMillis(500));
        ResponseEntity<ShortUrlResponse> created = rest.postForEntity("/api/v1/urls", request, ShortUrlResponse.class);
        assertThat(created.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        mockMvc.perform(get("/" + created.getBody().shortCode())).andExpect(status().isFound());
        Thread.sleep(700);
        mockMvc.perform(get("/" + created.getBody().shortCode())).andExpect(status().isGone());
    }

    @Test
    void idempotencyKeyReturnsSameCreatedUrl() {
        CreateUrlRequest request = new CreateUrlRequest("https://example.com/idempotent", "idem_alias", null);
        HttpHeaders headers = new HttpHeaders();
        headers.set("Idempotency-Key", "test-idempotency-key");
        HttpEntity<CreateUrlRequest> entity = new HttpEntity<>(request, headers);
        ResponseEntity<ShortUrlResponse> first = rest.postForEntity("/api/v1/urls", entity, ShortUrlResponse.class);
        ResponseEntity<ShortUrlResponse> second = rest.postForEntity("/api/v1/urls", entity, ShortUrlResponse.class);
        assertThat(first.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        assertThat(second.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        assertThat(second.getBody().id()).isEqualTo(first.getBody().id());
    }

    @Test
    void idempotencyKeyRejectsDifferentRequest() {
        rest.getRestTemplate().setErrorHandler(new org.springframework.web.client.ResponseErrorHandler() {
            @Override
            public boolean hasError(org.springframework.http.client.ClientHttpResponse response) {
                return false;
            }

            @Override
            public void handleError(org.springframework.http.client.ClientHttpResponse response) {
            }
        });
        HttpHeaders headers = new HttpHeaders();
        headers.set("Idempotency-Key", "conflicting-idempotency-key");
        HttpEntity<CreateUrlRequest> firstEntity =
            new HttpEntity<>(new CreateUrlRequest("https://example.com/one", "idem_one", null), headers);
        HttpEntity<CreateUrlRequest> secondEntity =
            new HttpEntity<>(new CreateUrlRequest("https://example.com/two", "idem_two", null), headers);

        ResponseEntity<ShortUrlResponse> first =
            rest.postForEntity("/api/v1/urls", firstEntity, ShortUrlResponse.class);
        ResponseEntity<ShortUrlResponse> second =
            rest.postForEntity("/api/v1/urls", secondEntity, ShortUrlResponse.class);

        assertThat(first.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        assertThat(second.getStatusCode()).isEqualTo(HttpStatus.CONFLICT);
    }

    @Test
    void redirectThroughputDemonstratesSingleNodeReadCapacity() throws Exception {
        CreateUrlRequest request = new CreateUrlRequest("https://example.com/load-test", "load_alias", null);
        ResponseEntity<ShortUrlResponse> created = rest.postForEntity("/api/v1/urls", request, ShortUrlResponse.class);
        assertThat(created.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        String code = created.getBody().shortCode();

        mockMvc.perform(get("/" + code)).andExpect(status().isFound());

        int redirectCount = 1_000;
        ExecutorService executor = Executors.newFixedThreadPool(20);
        Instant started = Instant.now();
        List<CompletableFuture<Void>> requests = new ArrayList<>(redirectCount);
        for (int i = 0; i < redirectCount; i++) {
            requests.add(CompletableFuture.runAsync(() -> {
                try {
                    mockMvc.perform(get("/" + code)).andExpect(status().isFound());
                } catch (Exception e) {
                    throw new RuntimeException(e);
                }
            }, executor));
        }
        CompletableFuture.allOf(requests.toArray(CompletableFuture[]::new)).join();
        executor.shutdown();
        Duration elapsed = Duration.between(started, Instant.now());
        double requestsPerSecond = redirectCount / Math.max(0.001, elapsed.toMillis() / 1000.0);
        System.out.printf("Redirect load demonstration: %d requests in %d ms (%.1f requests/second)%n",
            redirectCount, elapsed.toMillis(), requestsPerSecond);

        assertThat(requestsPerSecond)
            .as("redirect throughput (single Spring/H2 test node)")
            .isGreaterThanOrEqualTo(100.0);
    }
}
