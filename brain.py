import os
import re
import datetime
import urllib.request
import json
import tools
import config
import memory

class AIBrain:
    """
    AI Agent Brain supporting dynamic assistant name, 3-Stage Pipeline (STT -> LLM -> TTS),
    Groq & xAI Grok API Key Rotation, Custom System Instructions, PC File Access, Terminal Commands,
    and Long-Term Memory / Skill Execution.
    Now fully supports token-streaming for ultra-low latency playback!
    """

    def __init__(self, api_key: str = None):
        self.memory = memory.MemoryManager()

    def reset_chat(self):
        self.memory.clear_conversations()

    def get_assistant_name(self) -> str:
        return getattr(config, "ASSISTANT_NAME", "Alexander").strip() or "Alexander"

    def _build_messages(self, user_prompt: str, base_sys_prompt: str, capabilities: list = None) -> list:
        sys_prompt = base_sys_prompt
        
        if capabilities:
            sys_prompt += "\n\nYour additional capabilities: " + " ".join(capabilities)
            
        facts = self.memory.get_profile_facts()
        if facts:
            sys_prompt += "\n\nFacts you have learned about the user:\n" + "\n".join([f"- {f['fact']}" for f in facts])
            
        skills = self.memory.get_skills()
        if skills:
            sys_prompt += "\n\nYou have the following python skills available. To use one, output [RUN_SKILL: name].\n"
            sys_prompt += "\n".join([f"- {s['name']}" for s in skills])

        sys_prompt += "\n\nAutonomous Actions (Internal Tags):"
        sys_prompt += "\n1. To remember a fact about the user permanently, output: [LEARN: fact]"
        sys_prompt += "\n2. To write a python script for a new skill, output: [CREATE_SKILL: name] python code [/CREATE_SKILL]"
        
        messages = [{"role": "system", "content": sys_prompt}]
        for conv in self.memory.get_recent_conversations(10):
            messages.append(conv)
        messages.append({"role": "user", "content": user_prompt})
        
        return messages

    def _get_base_sys_prompt(self):
        name = self.get_assistant_name()
        default_sys = f"You are {name}, a helpful desktop voice assistant. Keep responses short (1-2 sentences max) suitable for voice audio."
        sys_prompt = getattr(config, "SYSTEM_INSTRUCTION", default_sys)
        if "Alexander" in sys_prompt and name != "Alexander":
            sys_prompt = sys_prompt.replace("Alexander", name)
        return sys_prompt

    def query_cerebras_ai(self, user_prompt: str):
        key = getattr(config, "CEREBRAS_API_KEY", "").strip()
        if not key:
            print("[Cerebras] No API key configured — skipping.")
            return

        url = "https://api.cerebras.ai/v1/chat/completions"
        model_name = getattr(config, "CEREBRAS_MODEL", "gemma-4-31b")
        
        capabilities = []
        if getattr(config, "LOCAL_FILE_ACCESS_ENABLED", False):
            capabilities.append("You can search, read, and list files on the user's PC drives.")
        if getattr(config, "TERMINAL_ACCESS_ENABLED", False):
            capabilities.append("You can run terminal commands (PowerShell/CMD) on the user's PC.")

        messages = self._build_messages(user_prompt, self._get_base_sys_prompt(), capabilities)

        payload = {
            "model": model_name,
            "messages": messages,
            "stream": True
        }
        
        try:
            print(f"[Cerebras] Streaming {model_name} with key ({key[:8]}...)...")
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}",
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                for line in resp:
                    line = line.decode('utf-8').strip()
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            data_json = json.loads(data_str)
                            delta = data_json['choices'][0].get('delta', {})
                            if 'content' in delta:
                                yield delta['content']
                        except Exception:
                            pass
        except Exception as e:
            print(f"[Cerebras] {model_name} error: {e}")

    def query_grok_ai(self, user_prompt: str):
        grok_keys = [
            getattr(config, "STT_API_KEY", "").strip(),
            getattr(config, "TTS_API_KEY", "").strip(),
            getattr(config, "GROK_API_KEY_1", "").strip(),
            getattr(config, "GROK_API_KEY_2", "").strip()
        ]
        grok_keys = [k for k in grok_keys if k]

        if not grok_keys:
            print("[Grok/Groq] No API keys configured — skipping.")
            return

        messages = self._build_messages(user_prompt, self._get_base_sys_prompt())

        for idx, key in enumerate(grok_keys):
            print(f"[Grok/Groq] Streaming key #{idx+1} ({key[:8]}...)...")

            if key.startswith("gsk_"):
                url = "https://api.groq.com/openai/v1/chat/completions"
                model_name = "llama-3.3-70b-versatile"
            else:
                url = "https://api.x.ai/v1/chat/completions"
                model_name = getattr(config, "GROK_MODEL", "grok-beta")

            payload = {
                "model": model_name,
                "messages": messages,
                "stream": True
            }
            try:
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode('utf-8'),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {key}",
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                    },
                    method="POST"
                )

                with urllib.request.urlopen(req, timeout=10) as resp:
                    for line in resp:
                        line = line.decode('utf-8').strip()
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str == "[DONE]":
                                break
                            try:
                                data_json = json.loads(data_str)
                                delta = data_json['choices'][0].get('delta', {})
                                if 'content' in delta:
                                    yield delta['content']
                            except Exception:
                                pass
                return # Stop trying keys on success
            except Exception as e:
                print(f"[Grok/Groq] Key #{idx+1} error: {e}.")

    def _detect_file_intent(self, p_lower: str):
        search_patterns = [
            r"(?:find|search|search for|locate|look for|looking for|where is|where's|do i have|can you find|is there a file|find me|show me where)\\s+(?:the\\s+|my\\s+|a\\s+)?(?:file\\s+)?(?:named?\\s+|called?\\s+)?(.+)",
            r"(?:find|search|locate)\\s+(.+?)(?:\\s+on\\s+my\\s+(?:pc|computer|drive))?$",
        ]
        for pattern in search_patterns:
            m = re.search(pattern, p_lower)
            if m:
                target = m.group(1).strip().strip("'\"")
                if target and not any(w in target for w in ["web", "google", "youtube", "internet", "browser"]):
                    return ("search", target)

        read_patterns = [
            r"(?:read|open|show|display|view|what's in|what is in|contents of|show me)\\s+(?:the\\s+|my\\s+|a\\s+)?(?:file\\s+)?(?:named?\\s+|called?\\s+)?(.+)",
        ]
        for pattern in read_patterns:
            m = re.search(pattern, p_lower)
            if m:
                target = m.group(1).strip().strip("'\"")
                if target and ("file" in p_lower or "." in target or any(ext in target for ext in [".txt", ".py", ".pdf", ".doc", ".csv", ".json", ".md", ".log"])):
                    return ("read", target)

        list_patterns = [
            r"(?:list|show|what's in|what is in|contents of|show me)\\s+(?:the\\s+)?(?:folder|directory|dir)\\s+(.+)",
            r"(?:list|show)\\s+(?:files in|files of|all files in)\\s+(.+)",
        ]
        for pattern in list_patterns:
            m = re.search(pattern, p_lower)
            if m:
                target = m.group(1).strip().strip("'\"")
                if target:
                    return ("list", target)
        return None

    def _detect_terminal_intent(self, p_lower: str):
        terminal_patterns = [
            r"(?:run|execute|exec)\\s+(?:the\\s+)?(?:command|cmd|terminal command|powershell command)?\\s*(.+)",
            r"(?:run|execute)\\s+(?:in\\s+)?(?:terminal|powershell|cmd|command prompt)\\s*:?\\s*(.+)",
            r"(?:open|launch|start)\\s+(?:terminal|powershell|cmd|command prompt)$",
            r"(?:in\\s+)?(?:terminal|powershell|cmd)\\s+(?:run|execute|type)\\s+(.+)",
        ]
        for pattern in terminal_patterns:
            m = re.search(pattern, p_lower)
            if m:
                cmd = m.group(1).strip() if m.lastindex else ""
                return cmd if cmd else "open_terminal"

        if any(phrase in p_lower for phrase in ["open terminal", "open powershell", "open cmd", "open command prompt", "launch terminal"]):
            return "open_terminal"
        return None
        
    def _parse_and_execute_autonomous_tags(self, response: str, user_prompt: str) -> str:
        """Parses response for autonomous tags, executes them, and returns cleaned spoken text."""
        cleaned_response = response
        
        # 1. Parse [LEARN: fact]
        learn_matches = re.finditer(r"\[LEARN:\s*(.+?)\]", cleaned_response, re.IGNORECASE)
        for m in learn_matches:
            fact = m.group(1).strip()
            self.memory.add_profile_fact(fact)
            print(f"[Brain] Learned new fact: {fact}")
        cleaned_response = re.sub(r"\[LEARN:\s*(.+?)\]", "", cleaned_response, flags=re.IGNORECASE)

        # 2. Parse [CREATE_SKILL: name] code [/CREATE_SKILL]
        skill_matches = re.finditer(r"\[CREATE_SKILL:\s*(.+?)\](.*?)\[/CREATE_SKILL\]", cleaned_response, re.IGNORECASE | re.DOTALL)
        for m in skill_matches:
            name = m.group(1).strip()
            code = m.group(2).strip()
            if code.startswith("```python"): code = code[9:]
            elif code.startswith("```"): code = code[3:]
            if code.endswith("```"): code = code[:-3]
            
            self.memory.add_skill(name, code.strip())
            print(f"[Brain] Created new skill: {name}")
        cleaned_response = re.sub(r"\[CREATE_SKILL:\s*(.+?)\](.*?)\[/CREATE_SKILL\]", "", cleaned_response, flags=re.IGNORECASE | re.DOTALL)

        # 3. Parse [RUN_SKILL: name]
        run_matches = list(re.finditer(r"\[RUN_SKILL:\s*(.+?)\]", cleaned_response, re.IGNORECASE))
        for m in run_matches:
            name = m.group(1).strip()
            print(f"[Brain] Running skill: {name}")
            result = self.memory.run_skill(name, user_prompt)
            print(f"[Brain] Skill {name} Result: {result}")
            if result and result != "Skill executed successfully (no result returned).":
                cleaned_response += f" {result}"
        cleaned_response = re.sub(r"\[RUN_SKILL:\s*(.+?)\]", "", cleaned_response, flags=re.IGNORECASE)

        return cleaned_response.strip()

    def stream_response(self, user_prompt: str):
        config.load_user_settings()

        p_clean = user_prompt.strip()
        p_lower = p_clean.lower()

        if not p_clean:
            yield "I didn't catch that. Could you please repeat?"
            return

        name = self.get_assistant_name()
        name_lower = name.lower()

        for wake_phrase in [f"hey {name_lower}", f"hi {name_lower}", f"ok {name_lower}", name_lower, "hey alexander", "alexander", "hey agent"]:
            if p_lower.startswith(wake_phrase):
                p_lower = p_lower[len(wake_phrase):].strip()
                p_clean = p_clean[len(wake_phrase):].strip()
                break

        if not p_clean:
            yield f"Yes? I'm {name}. How can I help you?"
            return

        self.memory.add_conversation("user", p_clean)
        
        response_to_yield = None

        if "your name is" in p_lower or "name is" in p_lower:
            response_to_yield = f"Understood! My name is {name}. Double-tap Space to activate me anytime."
        elif any(w in p_lower for w in ["time", "clock", "what time"]):
            now_str = datetime.datetime.now().strftime("%I:%M %p")
            response_to_yield = f"The current time is {now_str}."
        elif any(w in p_lower for w in ["date", "today", "day is it"]):
            today_str = datetime.datetime.now().strftime("%A, %B %d, %Y")
            response_to_yield = f"Today is {today_str}."
        elif "screenshot" in p_lower or "snip" in p_lower or "screen capture" in p_lower:
            result = tools.take_screenshot("desktop_screenshot.png")
            response_to_yield = f"{result} Screenshot saved locally."
            
        elif getattr(config, "LOCAL_FILE_ACCESS_ENABLED", False) and self._detect_file_intent(p_lower):
            action, target = self._detect_file_intent(p_lower)
            if action == "search":
                results = tools.search_local_file(target)
                if results:
                    paths_str = ", ".join([os.path.basename(r) for r in results[:3]])
                    response_to_yield = f"Found {len(results)} match(es): {paths_str}. Full path: {results[0]}"
                else:
                    response_to_yield = f"Could not find any file matching '{target}' on your PC."
            elif action == "read":
                results = tools.search_local_file(target, max_results=1)
                if results:
                    content = tools.read_local_file(results[0])
                    response_to_yield = content[:500]
                else:
                    response_to_yield = f"Could not find any file matching '{target}' on your PC."
            elif action == "list":
                listing = tools.list_directory(target)
                response_to_yield = listing[:500]

        elif "open " in p_lower or "launch " in p_lower:
            # User wants "open X" to default to local laptop application unless "website" or "browser" is specified
            allow_web = "website" in p_lower or "browser" in p_lower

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

            # Use word boundaries for noise removal so we don't break "whatsapp" or "apple"
            noise_words = [r"\bbrowser\b", r"\bweb\b", r"\bapp\b", r"\bapplication\b", r"from my pc", r"from pc", r"on my pc", r"for my pc"]
            for noise in noise_words:
                app_target = re.sub(noise, "", app_target, flags=re.IGNORECASE).strip()
            
            # Condense multiple spaces
            app_target = re.sub(r'\s+', ' ', app_target).strip()

            if app_target:
                result = tools.open_application(app_target, allow_web_fallback=allow_web)
                response_to_yield = result
                
        elif getattr(config, "TERMINAL_ACCESS_ENABLED", False) and self._detect_terminal_intent(p_lower):
            terminal_cmd = self._detect_terminal_intent(p_lower)
            if terminal_cmd == "open_terminal":
                tools.execute_cmd("start powershell")
                response_to_yield = "Opened PowerShell terminal."
            else:
                result = tools.execute_cmd(terminal_cmd)
                response_to_yield = result
                
        if response_to_yield:
            self.memory.add_conversation("assistant", response_to_yield)
            yield response_to_yield
            return

        # Cloud AI Pipelines
        cerebras_key = getattr(config, "CEREBRAS_API_KEY", "").strip()
        has_grok_keys = any([getattr(config, "STT_API_KEY", "").strip(), getattr(config, "TTS_API_KEY", "").strip(), getattr(config, "GROK_API_KEY_1", "").strip(), getattr(config, "GROK_API_KEY_2", "").strip()])
        
        # Determine priority (allow Groq/Grok if keys exist as they are smarter, else fallback to Cerebras)
        # Actually, let's keep Cerebras first as it's free and fast, unless Grok is specified
        ai_reply_generator = None
        if has_grok_keys:
            # We prioritize Grok/Groq keys now to boost intelligence per user request
            ai_reply_generator = self.query_grok_ai(p_clean)
        if not ai_reply_generator and cerebras_key:
            ai_reply_generator = self.query_cerebras_ai(p_clean)

        if ai_reply_generator:
            buffer = ""
            full_reply = ""
            for chunk in ai_reply_generator:
                if not chunk: continue
                buffer += chunk
                full_reply += chunk
                
                # If we are parsing a tag, wait until it closes
                if '[' in buffer and ']' not in buffer:
                    continue
                
                # Split and yield sentences on the fly
                match = re.search(r'([.!?]+)\\s+|\\n+', buffer)
                if match:
                    split_idx = match.end()
                    sentence = buffer[:split_idx].strip()
                    buffer = buffer[split_idx:]
                    
                    cleaned_sentence = self._parse_and_execute_autonomous_tags(sentence, p_clean)
                    if cleaned_sentence:
                        yield cleaned_sentence

            if buffer.strip():
                cleaned_sentence = self._parse_and_execute_autonomous_tags(buffer.strip(), p_clean)
                if cleaned_sentence:
                    yield cleaned_sentence

            final_clean = self._parse_and_execute_autonomous_tags(full_reply, p_clean)
            if not final_clean:
                final_clean = "(Silent Action Executed)"
            self.memory.add_conversation("assistant", final_clean)
            return

        # Offline Fallbacks
        if any(w in p_lower for w in ["hello", "hi", "hey", "greetings"]):
            fallback = f"Hello! I am {name}, your AI desktop assistant. How can I help you today?"
        elif any(w in p_lower for w in ["who are you", "what are you", "your name"]):
            fallback = f"I am {name}, your AI Voice Agent running on your PC."
        elif "help" in p_lower or "what can you do" in p_lower:
            fallback = f"I am {name}. I can open applications, search the web, execute terminal commands, and remember facts about you."
        else:
            fallback = "I'm not sure how to help with that. Could you rephrase?"
            
        self.memory.add_conversation("assistant", fallback)
        yield fallback
