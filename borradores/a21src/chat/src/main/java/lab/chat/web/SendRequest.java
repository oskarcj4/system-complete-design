package lab.chat.web;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record SendRequest(@NotBlank @Size(max = 2000) String content) {
}
