package com.example.shortener;

import jakarta.servlet.FilterChain;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import java.io.IOException;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.util.ReflectionTestUtils.getField;

class CreateRateLimitFilterTest {
    @Test
    void allowsTenCreatesThenRejectsTheEleventhPerRemoteAddress() throws Exception {
        CreateRateLimitFilter filter = new CreateRateLimitFilter();
        AtomicInteger forwarded = new AtomicInteger();

        for (int i = 0; i < 10; i++) {
            assertThat(create(filter, "198.51.100.10", forwarded).getStatus()).isEqualTo(200);
        }
        MockHttpServletResponse limited = create(filter, "198.51.100.10", forwarded);

        assertThat(limited.getStatus()).isEqualTo(429);
        assertThat(limited.getContentAsString()).contains("rate_limit_exceeded");
        assertThat(forwarded.get()).isEqualTo(10);
        assertThat(create(filter, "198.51.100.11", forwarded).getStatus()).isEqualTo(200);
    }

    @Test
    void expiredRequestsDoNotConsumeTheNextWindow() throws Exception {
        CreateRateLimitFilter filter = new CreateRateLimitFilter();
        @SuppressWarnings("unchecked")
        Map<String, Deque<Long>> requests =
            (Map<String, Deque<Long>>) getField(filter, "requests");
        Deque<Long> timestamps = new ArrayDeque<>();
        timestamps.add(System.currentTimeMillis() - 60_001);
        requests.put("198.51.100.12", timestamps);

        MockHttpServletResponse response = create(filter, "198.51.100.12", new AtomicInteger());

        assertThat(response.getStatus()).isEqualTo(200);
    }

    private MockHttpServletResponse create(CreateRateLimitFilter filter, String address,
                                           AtomicInteger forwarded) throws IOException, jakarta.servlet.ServletException {
        MockHttpServletRequest request = new MockHttpServletRequest("POST", "/api/v1/urls");
        request.setRemoteAddr(address);
        MockHttpServletResponse response = new MockHttpServletResponse();
        FilterChain chain = (req, res) -> forwarded.incrementAndGet();
        filter.doFilter(request, response, chain);
        return response;
    }
}
