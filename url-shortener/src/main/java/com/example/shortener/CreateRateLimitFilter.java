package com.example.shortener;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.concurrent.ConcurrentHashMap;

@Component
public class CreateRateLimitFilter extends OncePerRequestFilter {
    private final ConcurrentHashMap<String, Deque<Long>> requests = new ConcurrentHashMap<>();

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain chain) throws ServletException, IOException {
        if (!"POST".equalsIgnoreCase(request.getMethod()) ||
            !"/api/v1/urls".equals(request.getRequestURI())) {
            chain.doFilter(request, response);
            return;
        }
        String key = request.getRemoteAddr();
        long now = System.currentTimeMillis();
        Deque<Long> timestamps = requests.computeIfAbsent(key, ignored -> new ArrayDeque<>());
        synchronized (timestamps) {
            timestamps.removeIf(time -> now - time > 60_000);
            if (timestamps.size() >= 10) {
                response.setStatus(429);
                response.setContentType("application/json");
                response.getWriter().write("{\"error\":\"rate_limit_exceeded\"}");
                return;
            }
            timestamps.addLast(now);
        }
        chain.doFilter(request, response);
    }
}
