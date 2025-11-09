"""
AI Chatbot for Financial Information and Car Questions

This module provides an AI chatbot that can answer questions about:
- Financial information (loans, leases, payments)
- How leases/buying works
- General information about Toyota cars
"""
import reflex as rx
import requests
import os

# OpenRouter API configuration
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
CHAT_MODEL = "openai/gpt-4o"  # Using GPT-4o (GPT-5 doesn't exist yet, but you can change this)

SYSTEM_PROMPT = """You are a Toyota assistant. Help with:
- Financial questions (loans, leases, payments) - include "(For education only, not financial advice.)"
- Leasing vs buying comparisons
- Toyota vehicle info (hybrid tech, features, safety)

Always include relevant Toyota Financial Services links when discussing finances:
- Financing: [Apply here](https://www.toyotafinancial.com/)
- Leases: [Learn more](https://www.toyotafinancial.com/lease)
- Calculators: [Calculate payments](https://www.toyotafinancial.com/tools/calculators)
- Offers: [View offers](https://www.toyotafinancial.com/special-offers)
- Contact: [Get help](https://www.toyotafinancial.com/contact)

Format links as [text](url). Be friendly and concise."""


async def llm_reply(messages: list[tuple[str, str]]) -> str:
    """Send messages to OpenRouter API and return assistant reply."""
    if not OPENROUTER_API_KEY:
        return "Sorry, the API key is not configured. Please contact support."
    
    try:
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}] + [{"role": r, "content": c} for r, c in messages]
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://toyota-car-selector.com",  # Optional but recommended
            "X-Title": "Toyota Car Selector",  # Optional but recommended
        }
        r = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json={"model": CHAT_MODEL, "messages": msgs, "temperature": 0.7, "max_tokens": 500},
            timeout=30
        )
        if not r.ok:
            # Log error for debugging
            error_text = r.text[:500] if r.text else "Unknown error"
            print(f"OpenRouter error {r.status_code}: {error_text}")
            return "Sorry, I'm having trouble connecting to the AI service. Please try again later."
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"OpenRouter exception: {str(e)}")
        return "Sorry, I'm having trouble connecting. Please try again."


# ---- State -----------------------------------------------------------
class FinanceChatState(rx.State):
    open: bool = False
    input: str = ""
    messages: list[dict] = [{"role": "assistant", "content": "Hi! I'm your Toyota assistant. I can help with financial questions, leasing vs buying, and Toyota vehicle info. What would you like to know?"}]
    loading: bool = False

    def toggle(self): self.open = not self.open
    def close(self): self.open = False
    def set_input(self, v: str): self.input = v

    async def send(self):
        if self.loading or not (self.input or "").strip(): return
        self.messages.append({"role": "user", "content": self.input.strip()})
        self.input, self.loading = "", True
        yield
        try:
            reply = await llm_reply([(m["role"], m["content"]) for m in self.messages])
        except:
            reply = "Sorry, I encountered an error. Please try again."
        self.messages.append({"role": "assistant", "content": reply})
        self.loading = False


# ---- UI Components --------------------------------------------------------------
def _create_message_bubble(message: dict) -> rx.Component:
    from .constants import COLORS
    is_assistant = message["role"] == "assistant"
    return rx.box(
        rx.text(message["content"], font_size="14px", line_height="1.6", white_space="pre-wrap", class_name="chat-msg"),
        max_width="80%", padding="12px 16px", border_radius="16px", margin_bottom="12px",
        margin_left=rx.cond(is_assistant, "0", "auto"), margin_right=rx.cond(is_assistant, "auto", "0"),
        color=rx.cond(is_assistant, COLORS["gray_800"], "white"),
        bg=rx.cond(is_assistant, COLORS["gray_bg"], COLORS["red"]),
        box_shadow="0 2px 8px rgba(0,0,0,0.1)",
    )


def finance_chat() -> rx.Component:
    """
    AI Chatbot popup component with Toyota theme.
    Provides financial information, lease/buying guidance, and car information.
    """
    from .constants import COLORS
    
    return rx.cond(
        FinanceChatState.open,
        rx.box(
            # Backdrop
            rx.box(
                width="100%",
                height="100%",
                bg="rgba(0,0,0,0.5)",
                backdrop_filter="blur(4px)",
                position="absolute",
                top="0",
                left="0",
                on_click=FinanceChatState.close,
            ),
            # Modal container
            rx.box(
                rx.vstack(
                    # Header
                    rx.hstack(
                        rx.heading(
                            "💬 Toyota Assistant",
                            font_size="24px",
                            font_weight="700",
                            color=COLORS["gray_800"],
                            flex="1",
                        ),
                        rx.button(
                            "×",
                            font_size="28px",
                            color=COLORS["gray"],
                            bg="transparent",
                            _hover={"bg": COLORS["gray_100"]},
                            on_click=FinanceChatState.close,
                            padding="4px 12px",
                            border_radius="8px",
                        ),
                        spacing="4",
                        width="100%",
                        align_items="center",
                        margin_bottom="16",
                        padding_bottom="16",
                        border_bottom=f"1px solid {COLORS['gray_light']}",
                    ),
                    # Messages area (scrollable)
                    rx.box(
                        rx.vstack(
                            rx.html("<script>setInterval(()=>document.querySelectorAll('.chat-msg').forEach(e=>{if(!e.dataset.done){e.innerHTML=e.textContent.replace(/\\[([^\\]]+)\\]\\(([^\\)]+)\\)/g,'<a href=\"$2\" target=\"_blank\" style=\"color:#EB0A1E;text-decoration:underline;font-weight:500\">$1</a>');e.dataset.done=1}}),200)</script>"),
                            rx.foreach(FinanceChatState.messages, _create_message_bubble),
                            rx.cond(FinanceChatState.loading, rx.text("Thinking…", font_size="14px", color=COLORS["gray"], font_style="italic", padding="12px 16px")),
                            spacing="0", width="100%", align_items="flex-start",
                        ),
                        width="100%", max_height="400px", overflow_y="auto", padding="16px", margin_bottom="16", flex="1",
                    ),
                    # Input area
                    rx.hstack(
                        rx.text_area(
                            placeholder="Ask about financing, leases, payments, or car features...",
                            value=FinanceChatState.input,
                            on_change=FinanceChatState.set_input,
                            flex="1",
                            border=f"1px solid {COLORS['gray_light']}",
                            border_radius="12px",
                            padding="16px",
                            font_size="14px",
                            min_height="80px",
                            max_height="120px",
                            _focus={"outline": "none", "border": f"2px solid {COLORS['red']}"},
                            resize="vertical",
                        ),
                        rx.button(
                            "Send",
                            on_click=FinanceChatState.send,
                            disabled=FinanceChatState.loading,
                            bg=COLORS["red"],
                            color="white",
                            _hover={"bg": COLORS["red_dark"]},
                            border_radius="12px",
                            padding="12px 24px",
                            font_weight="500",
                            cursor=rx.cond(FinanceChatState.loading, "not-allowed", "pointer"),
                            opacity=rx.cond(FinanceChatState.loading, "0.7", "1"),
                        ),
                        spacing="8",
                        width="100%",
                        align_items="center",
                    ),
                    spacing="4",
                    width="100%",
                    align_items="stretch",
                ),
                bg=COLORS["white"],
                border_radius="24px",
                padding="32px",
                box_shadow="0 20px 60px rgba(0,0,0,0.3)",
                max_width="600px",
                width="90%",
                max_height="80vh",
                position="relative",
                z_index="10000",
                display="flex",
                flex_direction="column",
            ),
            position="fixed",
            top="0",
            left="0",
            width="100%",
            height="100%",
            display="flex",
            align_items="center",
            justify_content="center",
            z_index="9999",
        ),
    )


def finance_chat_button() -> rx.Component:
    from .constants import COLORS
    return rx.button("💬", on_click=FinanceChatState.toggle, position="fixed", right="24px", bottom="24px", z_index="9998",
                     width="64px", height="64px", border_radius="9999px", bg=COLORS["red"], color="white", font_size="28px",
                     box_shadow="0 10px 25px rgba(235, 10, 30, 0.4)", cursor="pointer", _hover={"bg": COLORS["red_dark"], "transform": "scale(1.05)"}, transition="all 0.3s ease")
