package com.example.shortener;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.MOCK)
@AutoConfigureMockMvc
@ActiveProfiles("test")
@TestPropertySource(properties = "app.redirect-status=301")
class ConfiguredRedirectStatusTest {
    @Autowired
    MockMvc mockMvc;

    @Autowired
    ShortUrlRepository repository;

    @Test
    void redirectUsesConfiguredPermanentStatus() throws Exception {
        repository.saveAndFlush(new ShortUrl(
            "configured_redirect", "https://example.com/configured", null, null));

        mockMvc.perform(get("/configured_redirect"))
            .andExpect(status().isMovedPermanently())
            .andExpect(header().string("Location", "https://example.com/configured"));
    }
}
