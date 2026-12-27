package shop;

import javax.servlet.http.HttpServletRequest;
import javax.sql.DataSource;
import javax.validation.Valid;
import javax.validation.constraints.NotBlank;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;

@RestController
public class OrderController {
    private final JdbcTemplate db;

    public OrderController(DataSource source) {
        this.db = new JdbcTemplate(source);
    }

    @PostMapping("/orders")
    public String create(@Valid @RequestBody Order order, HttpServletRequest request) {
        Integer one = db.queryForObject("select 1", Integer.class);
        return order.sku + ":" + one + ":" + request.getMethod();
    }

    @GetMapping("/orders")
    public String list() {
        return "orders";
    }

    public static class Order {
        @NotBlank
        public String sku;
    }
}
