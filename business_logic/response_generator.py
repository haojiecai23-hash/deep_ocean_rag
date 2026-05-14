# 响应生成器
from typing import List, Dict, Any, Optional
from .llm_interface import LLMInterface
from .hallucination_check import HallucinationChecker
from ..infra.config import Config

class ResponseGenerator:
    """响应生成器，整合LLM接口和防幻觉检查机制"""
    
    def __init__(self, config: Config):
        """初始化响应生成器
        
        Args:
            config: 配置实例
        """
        self.config = config
        self.llm = LLMInterface(config)
        self.hallucination_checker = HallucinationChecker(config)
    
    def generate_response(self, query: str, retrieved_chunks: List[Dict[str, Any]], 
                         system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """生成响应
        
        Args:
            query: 用户查询
            retrieved_chunks: 检索到的块
            system_prompt: 系统提示
        
        Returns:
            生成的响应
        """
        # 构建上下文
        context = "\n\n".join([chunk.get("full_context", chunk.get("text", "")) for chunk in retrieved_chunks])
        
        # 如果没有检索到相关内容
        if not context.strip():
            return {
                "answer": f"抱歉，没有找到与 '{query}' 相关的内容。",
                "citations": [],
                "is_valid": True,
                "explanation": "未检索到相关内容"
            }
        
        # 生成初始响应
        try:
            initial_response = self.llm.generate_response(query, retrieved_chunks, system_prompt)
        except Exception as e:
            return {
                "answer": f"生成响应时出错：{str(e)}",
                "citations": [],
                "is_valid": False,
                "explanation": f"LLM调用失败：{str(e)}"
            }
        
        # 检查幻觉
        hallucination_result = self.hallucination_checker.validate_response(initial_response, context)
        
        # 如果检测到幻觉，生成安全响应
        if not hallucination_result["is_valid"]:
            safe_response = self.hallucination_checker.get_safe_response(query)
            return {
                **safe_response,
                "is_valid": False,  # 添加is_valid字段
                "hallucination_check": hallucination_result,
                "original_response": initial_response
            }
        
        # 返回有效响应
        return {
            **initial_response,
            "is_valid": True,
            "hallucination_check": hallucination_result,
            "retrieved_chunks": len(retrieved_chunks)
        }
    
    def generate_with_retry(self, query: str, retrieved_chunks: List[Dict[str, Any]], 
                           max_retries: int = 2) -> Dict[str, Any]:
        """带重试机制的响应生成
        
        Args:
            query: 用户查询
            retrieved_chunks: 检索到的块
            max_retries: 最大重试次数
        
        Returns:
            生成的响应
        """
        for i in range(max_retries + 1):
            response = self.generate_response(query, retrieved_chunks)
            if response["is_valid"] or i == max_retries:
                response["retry_count"] = i
                return response
        
        # 理论上不会到达这里，但作为安全保障
        return {
            "answer": f"抱歉，无法生成关于 '{query}' 的有效响应。",
            "citations": [],
            "is_valid": False,
            "explanation": "多次尝试后仍无法生成有效响应",
            "retry_count": max_retries
        }
    
    def format_response(self, response: Dict[str, Any]) -> str:
        """格式化响应为可读文本
        
        Args:
            response: 生成的响应
        
        Returns:
            格式化后的文本
        """
        answer = response.get("answer", "")
        citations = response.get("citations", [])
        
        # 构建引用部分
        citation_text = ""
        if citations:
            citation_text = "\n\n**引用：**\n"
            for i, citation in enumerate(citations, 1):
                source = citation.get("source", "未知来源")
                page = citation.get("page", "未知页码")
                content = citation.get("content", "")[:100] + "..." if len(citation.get("content", "")) > 100 else citation.get("content", "")
                citation_text += f"[{i}] {source} (第 {page} 页)：{content}\n"
        
        return f"{answer}{citation_text}"
    
    def get_statistics(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """获取响应统计信息
        
        Args:
            response: 生成的响应
        
        Returns:
            统计信息
        """
        return {
            "is_valid": response.get("is_valid", False),
            "retrieved_chunks": response.get("retrieved_chunks", 0),
            "citation_count": len(response.get("citations", [])),
            "has_hallucination": not response.get("is_valid", False),
            "retry_count": response.get("retry_count", 0)
        }
