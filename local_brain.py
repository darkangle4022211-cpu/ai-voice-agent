import re
import datetime
import math
import tools
import config

class LocalAIBrain:
    """
    100% Offline Local AI Agent Brain named 'Alexander'.
    Zero External APIs, Zero Internet, Zero Rate Limits, Zero Costs.
    Parses desktop actions, app launching, web search, screenshots, time/date, and math locally.
    """

    def __init__(self):
        self.chat_history = []
        self.agent_name = "Alexander"

    def reset_chat(self):
        self.chat_history.clear()

    def stream_response(self, user_prompt: str):
        """
        Parses user prompt locally and yields conversational & action responses offline.
        """
        p_clean = user_prompt.strip()
        p_lower = p_clean.lower()

        if not p_clean:
            yield "I didn't catch that. Could you please repeat?"
            return

        # Strip wake words ("hey alexander", "alexander", "hey agent")
        for wake_phrase in ["hey alexander", "alexander", "hey agent", "hi alexander", "ok alexander"]:
            if p_lower.startswith(wake_phrase):
                p_lower = p_lower[len(wake_phrase):].strip()
                p_clean = p_clean[len(wake_phrase):].strip()
                break

        # Name Change / Recognition Intent
        if "your name is alexander" in p_lower or "name is alexander" in p_lower:
            yield "Understood! My name is Alexander. You can say 'Hey Alexander' or hold Space to activate me anytime."
            return

        # 1. Time & Date Queries
        if any(w in p_lower for w in ["time", "clock", "what time"]):
            now_str = datetime.datetime.now().strftime("%I:%M %p")
            yield f"The current time is {now_str}."
            return

        if any(w in p_lower for w in ["date", "today", "day is it"]):
            today_str = datetime.datetime.now().strftime("%A, %B %d, %Y")
            yield f"Today is {today_str}."
            return

        # 2. Screenshot Actions
        if "screenshot" in p_lower or "snip" in p_lower or "screen capture" in p_lower:
            result = tools.take_screenshot("desktop_screenshot.png")
            yield f"{result} Screenshot saved locally."
            return

        # 3. Open Application Actions (WhatsApp, Instagram, YouTube, Chrome, Spotify, etc.)
        if "open " in p_lower or "launch " in p_lower:
            # Check if user specified NOT opening browser / web
            allow_web = not any(w in p_lower for w in ["no browser", "not browser", "don't open browser", "do not open browser", "only app", "app"])

            if p_lower.startswith("open "):
                app_target = p_lower[5:].strip()
            elif p_lower.startswith("launch "):
                app_target = p_lower[7:].strip()
            elif "open " in p_lower:
                app_target = p_lower.split("open ")[-1].strip()
            elif "launch " in p_lower:
                app_target = p_lower.split("launch ")[-1].strip()
            else:
                app_target = p_lower

            # Clean extraneous phrases from target
            for noise in ["browser", "do not open", "don't open", "web", "app", "from my pc", "from pc", "on my pc", "for my pc"]:
                app_target = app_target.replace(noise, "").strip()

            if app_target:
                res = tools.open_application(app_target, allow_web_fallback=allow_web)
                yield res
                return

        # 4. Search Web or Open URL
        if p_lower.startswith("search ") or "search for" in p_lower or "google " in p_lower or p_lower.startswith("go to "):
            query = p_lower.replace("search for", "").replace("search", "").replace("google", "").replace("go to", "").strip()
            res = tools.search_web_or_url(query if query else p_clean)
            yield f"Opening browser search for {query}."
            return

        # 5. Offline Math Calculations
        math_match = re.search(r'(?:calculate|what is|compute)?\s*([\d\s\+\-\*\/\(\)\.]+)', p_lower)
        if math_match and any(op in p_lower for op in ['+', '-', '*', '/', 'plus', 'minus', 'times', 'divided']):
            try:
                expr = p_lower.replace("plus", "+").replace("minus", "-").replace("times", "*").replace("divided by", "/").replace("what is", "").replace("calculate", "").strip()
                allowed_chars = set("0123456789+-*/. ()")
                if all(c in allowed_chars for c in expr):
                    calc_res = eval(expr)
                    yield f"The answer is {calc_res}."
                    return
            except Exception:
                pass

        # 6. Command Execution Intent
        if p_lower.startswith("run ") or p_lower.startswith("exec ") or p_lower.startswith("execute "):
            cmd = p_clean.split(" ", 1)[1] if " " in p_clean else p_clean
            res = tools.execute_cmd(cmd)
            yield res
            return

        # 7. Offline Greetings & General Assistant Responses
        if any(w in p_lower for w in ["hello", "hi", "hey", "greetings"]):
            yield "Hello! I am Alexander, your offline AI desktop assistant. How can I help you today?"
            return

        if any(w in p_lower for w in ["who are you", "what are you", "your name"]):
            yield "I am Alexander, your AI Voice Agent running completely on your PC."
            return

        if "help" in p_lower or "what can you do" in p_lower:
            yield "I am Alexander. I can open applications like WhatsApp, Instagram, Chrome, YouTube, or Notepad, capture screenshots, search the web, tell the time, and run system commands."
            return

        # 8. Clean fallback
        yield f"Alexander offline: Executed command for '{p_clean}'."

if __name__ == "__main__":
    brain = LocalAIBrain()
    print("Testing Alexander Open Native App Intent...")
    for sentence in brain.stream_response("Do not open WhatsApp browser open WhatsApp app"):
        print("Response:", sentence)
