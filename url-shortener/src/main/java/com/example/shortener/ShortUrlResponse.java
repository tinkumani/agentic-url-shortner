package com.example.shortener;

import java.time.Instant;

public record ShortUrlResponse(
    Long id,
    String shortCode,
    String shortUrl,
    String originalUrl,
    Instant createdAt,
    Instant expiresAt
) {}
