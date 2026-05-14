# LLM接口（强制JSON输出）
import json
import requests
from typing import Dict, Any, Optional
from ..infra.config import Config

class LLMInterface:
    """LLM接口，用于与大语言模型交互，支持强制JSON输出"""
    
    def __init__(self, config: Config):
        """初始化LLM接口
        
        Args:
            config: 配置实例
        """
        self.config = config
        # 尝试从不同路径获取LLM配置
        self.llm_config = config.get("llm", {}) or config.get("business_logic.llm", {})
        self.model = self.llm_config.get("model", "llama3")
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None, 
                 temperature: float = 0.7, max_tokens: int = 1024, 
                 force_json: bool = True) -> Dict[str, Any]:
        """生成文本
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 生成温度
            max_tokens: 最大生成 tokens
            force_json: 是否强制JSON输出
        
        Returns:
            生成结果
        """
        if force_json:
            # 添加强制JSON输出的提示
            prompt = f"{prompt}\n\n请严格按照JSON格式输出，不要添加任何额外内容。"
            if system_prompt:
                system_prompt = f"{system_prompt}\n\n请严格按照JSON格式输出，不要添加任何额外内容。"
        
        # 调用不同的LLM服务
        llm_type = self.llm_config.get("type", "ollama")  # 默认使用ollama
        if llm_type == "openai":
            return self._call_openai(prompt, system_prompt, temperature, max_tokens)
        elif llm_type == "ollama":
            return self._call_ollama(prompt, system_prompt, temperature, max_tokens)
        elif llm_type == "custom":
            return self._call_custom(prompt, system_prompt, temperature, max_tokens)
        else:
            raise ValueError(f"Unsupported LLM type: {llm_type}")
    
    def _call_openai(self, prompt: str, system_prompt: Optional[str] = None, 
                     temperature: float = 0.7, max_tokens: int = 1024) -> Dict[str, Any]:
        """调用OpenAI API
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 生成温度
            max_tokens: 最大生成 tokens
        
        Returns:
            生成结果
        """
        import openai
        
        openai.api_key = self.llm_config.get("api_key")
        openai.base_url = self.llm_config.get("base_url")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = openai.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {"error": "Invalid JSON response", "content": content}
    
    def _call_ollama(self, prompt: str, system_prompt: Optional[str] = None, 
                     temperature: float = 0.7, max_tokens: int = 1024) -> Dict[str, Any]:
        """调用Ollama API
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 生成温度
            max_tokens: 最大生成 tokens
        
        Returns:
            生成结果
        """
        base_url = self.llm_config.get("base_url", "http://localhost:11434")
        url = base_url + "/api/chat"
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": False  # 禁用流式输出
        }
        
        response = requests.post(url, json=data, timeout=120)  # 增加超时时间到120秒
        response.raise_for_status()
        
        result = response.json()
        content = result.get("message", {}).get("content", "")
        
        try:
            # 尝试直接解析JSON
            return json.loads(content)
        except json.JSONDecodeError:
            # 如果失败，尝试提取JSON部分
            import re
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            # 如果仍然失败，返回错误信息
            return {"error": "Invalid JSON response", "content": content, "answer": content}
    
    def _call_custom(self, prompt: str, system_prompt: Optional[str] = None, 
                     temperature: float = 0.7, max_tokens: int = 1024) -> Dict[str, Any]:
        """调用自定义LLM API
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 生成温度
            max_tokens: 最大生成 tokens
            
        Returns:
            生成结果
        """
        url = self.llm_config.get("endpoint")
        headers = self.llm_config.get("headers", {})
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"}
        }
        
        response = requests.post(url, json=data, headers=headers)
        response.raise_for_status()
        
        result = response.json()
        # 假设自定义API返回的结构与OpenAI类似
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {"error": "Invalid JSON response", "content": content}
    
    def _validate_response(self, response: Dict[str, Any], retrieved_chunks: list) -> Dict[str, Any]:
        """验证和修复响应格式

        策略：
        1. 从 answer 文本中解析 [块N] 内联标注
        2. 若无内联标注，则使用 LLM 返回的 citations 中的 chunk_number
        3. 引用内容始终取自原始检索块（非LLM生成），保证真实性
        4. 将 [块N] 替换为 [N] 用于展示
        """
        import re

        if not isinstance(response, dict):
            return {
                "answer": str(response),
                "citations": [],
                "confidence": "low",
                "based_on_context": False,
                "is_valid": True,
                "error": "Invalid response format"
            }

        answer = response.get("answer", "")
        confidence = response.get("confidence", "medium")
        based_on_context = response.get("based_on_context", True)

        # ── Step 1: 从 answer 文本中提取 [块N] 内联标注 ──────────────────
        inline_refs = [int(m) for m in re.findall(r'\[块\s*(\d+)\]', answer)]

        # ── Step 2: 若无内联标注，回退到 LLM 提供的 citations 数组 ────────
        if not inline_refs:
            for c in response.get("citations", []):
                if isinstance(c, dict):
                    try:
                        num = int(c.get("chunk_number", 0))
                        if num > 0:
                            inline_refs.append(num)
                    except (ValueError, TypeError):
                        pass
            # 去重并排序
            inline_refs = sorted(set(inline_refs))

        # ── Step 3: 兜底 — 如果仍无任何引用，引用所有检索块 ──────────────
        if not inline_refs:
            inline_refs = list(range(1, len(retrieved_chunks) + 1))

        # ── Step 4: 构建引用列表，内容取自原始块（保证真实性） ─────────────
        fixed_citations = []
        ref_order_map: Dict[int, int] = {}   # block_num → citation display index

        for block_num in dict.fromkeys(inline_refs):   # 保持顺序并去重
            idx = block_num - 1
            if not (0 <= idx < len(retrieved_chunks)):
                continue
            chunk = retrieved_chunks[idx]
            display_idx = len(fixed_citations) + 1
            ref_order_map[block_num] = display_idx

            # 引用内容：取原始块前 200 字，确保真实可溯源
            chunk_text = chunk.get("text", "")
            snippet = chunk_text[:200] + ("..." if len(chunk_text) > 200 else "")

            fixed_citations.append({
                "chunk_id": chunk.get("id", f"chunk_{idx}"),
                "source": chunk.get("source", "未知来源"),
                "page": chunk.get("page_num") if chunk.get("page_num") is not None else "未知页码",
                "content": snippet,
                "chunk_number": block_num,
            })

        # ── Step 5: 将 answer 中的 [块N] 替换为展示用的 [N] ──────────────
        def replace_ref(m):
            num = int(m.group(1))
            mapped = ref_order_map.get(num)
            return f"[{mapped}]" if mapped else m.group(0)

        clean_answer = re.sub(r'\[块\s*(\d+)\]', replace_ref, answer)

        return {
            "answer": clean_answer,
            "citations": fixed_citations,
            "confidence": confidence if confidence in ("high", "medium", "low") else "medium",
            "based_on_context": bool(based_on_context),
            "is_valid": True,
            "error": response.get("error"),
        }
    
    def generate_response(self, prompt: str, retrieved_chunks: list, 
                         system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """生成基于检索结果的响应，增强幻觉预防和引用生成
        
        Args:
            prompt: 用户查询
            retrieved_chunks: 检索到的块
            system_prompt: 系统提示
            
        Returns:
            生成的响应
        """
        # 构建上下文，为每个块添加唯一标识符用于引用
        chunk_contexts = []
        for i, chunk in enumerate(retrieved_chunks):
            chunk_text = chunk.get("full_context", chunk.get("text", ""))
            source = chunk.get("source", "未知来源")
            page = chunk.get("page_num", "未知页码")
            chunk_id = chunk.get("id", f"chunk_{i}")
            
            chunk_context = f"""
            [块 {i+1} - 来源: {source}, 页码: {page}, ID: {chunk_id}]
            {chunk_text}
            """
            chunk_contexts.append(chunk_context)
        
        context = "\n\n".join(chunk_contexts)
        
        # 构建系统提示，增强幻觉预防
        default_system_prompt = """
        你是一个专业的学术论文助手，严格基于提供的上下文回答用户问题。
        请遵循以下规则：
        1. 只使用提供的上下文信息，绝不添加任何外部知识或假设
        2. 对于不确定的内容，明确说明"根据提供的上下文无法确定"或类似表述
        3. 每个回答必须包含精确的引用，标明信息来源的块编号和来源文档
        4. 回答要准确、专业，符合学术规范
        5. 对于数学公式和技术细节，要严格按照上下文内容呈现
        6. 如果上下文中提到了多个模型或方法，请全部列出并说明
        7. 回答要简洁明了，直接回答用户的问题
        """
        
        final_system_prompt = system_prompt if system_prompt else default_system_prompt
        
        # 构建完整提示
        full_prompt = f"""
        上下文信息（请严格基于以下内容回答）：
        {context}

        用户问题：
        {prompt}

        回答要求：
        1. 回答必须完全基于上方的上下文，不得添加任何外部知识
        2. 每引用一个块的内容，必须在句末添加内联标注 [块N]，N 为块编号（如：[块1]、[块2]）
           示例："masked diffusion 可用于超分辨率[块1]，SDIFT 是另一种方法[块2]。"
        3. 如果上下文中有多个模型/方法，请全部列举并分别标注来源
        4. 对无法从上下文回答的问题，明确说明"根据提供的上下文无法确定"
        5. citations 数组只需列出 answer 中实际引用的块编号即可

        输出格式（严格JSON）：
        {{
            "answer": "含 [块N] 内联标注的详细回答",
            "citations": [
                {{
                    "chunk_number": 块编号（整数）,
                    "content_hint": "该块中被引用的关键句（原文摘录，不要总结）"
                }}
            ],
            "confidence": "high|medium|low",
            "based_on_context": true
        }}
        """
        
        response = self.generate(full_prompt, final_system_prompt, force_json=True, temperature=0.3, max_tokens=2048)
        
        # 验证和修复响应格式
        return self._validate_response(response, retrieved_chunks)
