CREATE TABLE short_urls (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    short_code VARCHAR(64) NOT NULL UNIQUE,
    original_url VARCHAR(2048) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    idempotency_key VARCHAR(255),
    custom_alias_requested BOOLEAN NOT NULL DEFAULT FALSE,
    version BIGINT NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX uk_short_urls_idempotency ON short_urls(idempotency_key);

CREATE TABLE click_events (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    short_url_id BIGINT NOT NULL,
    clicked_at TIMESTAMP WITH TIME ZONE NOT NULL,
    referrer VARCHAR(2048),
    user_agent VARCHAR(1024),
    country_code VARCHAR(2),
    correlation_id VARCHAR(64),
    CONSTRAINT fk_click_short_url FOREIGN KEY (short_url_id) REFERENCES short_urls(id)
);

CREATE TABLE daily_analytics (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    short_url_id BIGINT NOT NULL,
    analytics_date DATE NOT NULL,
    click_count BIGINT NOT NULL DEFAULT 0,
    CONSTRAINT fk_daily_short_url FOREIGN KEY (short_url_id) REFERENCES short_urls(id),
    CONSTRAINT uk_daily_url_date UNIQUE(short_url_id, analytics_date)
);
