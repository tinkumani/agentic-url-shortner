package com.example.shortener;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.Optional;

public interface ShortUrlRepository extends JpaRepository<ShortUrl, Long> {
    interface RedirectState {
        Long getId();
        String getOriginalUrl();
        Instant getExpiresAt();
        boolean getActive();
    }

    Optional<ShortUrl> findByIdempotencyKey(String idempotencyKey);

    Optional<ShortUrl> findByShortCode(String shortCode);

    @Query("""
        SELECT u.id AS id, u.originalUrl AS originalUrl, u.expiresAt AS expiresAt, u.active AS active
        FROM ShortUrl u WHERE u.shortCode = :code
        """)
    Optional<RedirectState> findRedirectState(@Param("code") String code);

    boolean existsByShortCode(String shortCode);
}
