package com.example.shortener;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "short_urls")
public class ShortUrl {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(name="short_code", nullable=false, unique=true)
    private String shortCode;
    @Column(name="original_url", nullable=false, length=2048)
    private String originalUrl;
    @Column(name="created_at", nullable=false)
    private Instant createdAt;
    @Column(name="expires_at")
    private Instant expiresAt;
    @Column(name="is_active", nullable=false)
    private boolean active = true;
    @Column(name="idempotency_key")
    private String idempotencyKey;
    @Column(name="custom_alias_requested", nullable=false)
    private boolean customAliasRequested;

    protected ShortUrl() {}
    public ShortUrl(String shortCode, String originalUrl, Instant expiresAt, String idempotencyKey) {
        this(shortCode, originalUrl, expiresAt, idempotencyKey, false);
    }
    public ShortUrl(String shortCode, String originalUrl, Instant expiresAt, String idempotencyKey,
                    boolean customAliasRequested) {
        this.shortCode = shortCode;
        this.originalUrl = originalUrl;
        this.createdAt = Instant.now();
        this.expiresAt = expiresAt;
        this.idempotencyKey = idempotencyKey;
        this.customAliasRequested = customAliasRequested;
    }
    public Long getId() { return id; }
    public String getShortCode() { return shortCode; }
    public String getOriginalUrl() { return originalUrl; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getExpiresAt() { return expiresAt; }
    public boolean isActive() { return active; }
    public void deactivate() { active = false; }
    public boolean isExpired(Instant now) { return expiresAt != null && !expiresAt.isAfter(now); }
    public String getIdempotencyKey() { return idempotencyKey; }
    public boolean isCustomAliasRequested() { return customAliasRequested; }
}
