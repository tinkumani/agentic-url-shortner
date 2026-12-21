package com.example.shortener;

import jakarta.servlet.http.HttpServletResponse;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
public class UrlController {
    private final UrlService service;
    @Value("${app.redirect-status:302}")
    private int redirectStatus;

    public UrlController(UrlService service) { this.service = service; }

    @PostMapping("/api/v1/urls")
    public ResponseEntity<ShortUrlResponse> create(@Valid @RequestBody CreateUrlRequest request,
                                                   @RequestHeader(value="Idempotency-Key", required=false) String key) {
        return ResponseEntity.status(HttpStatus.CREATED).body(service.create(request, key));
    }

    @GetMapping("/api/v1/urls/{code}")
    public ShortUrlResponse details(@PathVariable String code) { return service.get(code); }

    @DeleteMapping("/api/v1/urls/{code}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void deactivate(@PathVariable String code) { service.deactivate(code); }

    @GetMapping("/{code}")
    public void redirect(@PathVariable String code,
                         @RequestHeader(value="Referer", required=false) String referrer,
                         @RequestHeader(value="User-Agent", required=false) String userAgent,
                         @RequestHeader(value="X-Correlation-ID", required=false) String correlationId,
                         HttpServletResponse response) throws Exception {
        ShortUrl url = service.lookupForRedirect(code, referrer, userAgent, correlationId);
        response.setHeader("Location", url.getOriginalUrl());
        if (redirectStatus != 301 && redirectStatus != 302 && redirectStatus != 307 && redirectStatus != 308) {
            throw new IllegalStateException("app.redirect-status must be 301, 302, 307, or 308");
        }
        response.setStatus(redirectStatus);
    }

    @GetMapping("/api/v1/urls/{code}/analytics")
    public java.util.Map<String,Object> analytics(@PathVariable String code) {
        return service.analytics(code);
    }
}
