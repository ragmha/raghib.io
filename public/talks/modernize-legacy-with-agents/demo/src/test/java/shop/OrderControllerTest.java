package shop;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class OrderControllerTest {
    @Autowired MockMvc mvc;

    @Test
    void createsAnOrder() throws Exception {
        mvc.perform(post("/orders").contentType("application/json").content("{\"sku\":\"A1\"}"))
            .andExpect(status().isOk()).andExpect(content().string("A1:1:POST"));
    }

    @Test
    void rejectsAnEmptySku() throws Exception {
        mvc.perform(post("/orders").contentType("application/json").content("{\"sku\":\"\"}"))
            .andExpect(status().isBadRequest());
    }

    /** Clients in the field call this address with a slash at the end. */
    @Test
    void keepsTheTrailingSlashAddress() throws Exception {
        mvc.perform(get("/orders/")).andExpect(status().isOk());
    }
}
