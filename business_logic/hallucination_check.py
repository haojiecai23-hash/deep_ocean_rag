# 防幻觉兜底机制
from typing import List, Dict, Any
import re
from ..infra.config import Config

class HallucinationChecker:
    """防幻觉检查器，用于验证LLM生成的回答是否基于提供的上下文"""
    
    def __init__(self, config: Config):
        """初始化防幻觉检查器
        
        Args:
            config: 配置实例
        """
        self.config = config
        # 尝试从不同路径获取幻觉检查配置
        hallucination_config = config.get("hallucination", {}) or config.get("business_logic.hallucination", {})
        self.threshold = hallucination_config.get("threshold", 0.3)  # 降低默认阈值
        self.strict_mode = hallucination_config.get("strict_mode", False)  # 默认关闭严格模式
    
    def check_hallucination(self, answer: str, context: str) -> Dict[str, Any]:
        """检查回答是否包含幻觉
        
        Args:
            answer: LLM生成的回答
            context: 提供的上下文
        
        Returns:
            检查结果，包含是否存在幻觉、置信度和建议
        """
        # 提取关键词
        answer_keywords = self._extract_keywords(answer)
        context_keywords = self._extract_keywords(context)
        
        # 计算关键词匹配度
        if not answer_keywords:
            return {
                "is_hallucination": False,
                "confidence": 1.0,
                "explanation": "回答为空或无有效关键词"
            }
        
        # 计算匹配的关键词数量
        matched_keywords = set(answer_keywords) & set(context_keywords)
        match_ratio = len(matched_keywords) / len(answer_keywords)
        
        # 检查是否包含上下文外的关键信息
        has_extraneous_info = self._has_extraneous_info(answer, context)
        
        # 综合判断
        is_hallucination = match_ratio < self.threshold or has_extraneous_info
        
        return {
            "is_hallucination": is_hallucination,
            "confidence": match_ratio,
            "matched_keywords": list(matched_keywords),
            "answer_keywords": list(answer_keywords),
            "context_keywords": list(context_keywords),
            "explanation": f"关键词匹配度: {match_ratio:.2f}, 包含上下文外信息: {has_extraneous_info}",
            "suggestion": "请基于提供的上下文重新回答" if is_hallucination else "回答符合要求"
        }
    
    def _extract_keywords(self, text: str) -> set:
        """提取文本中的关键词
        
        Args:
            text: 输入文本
        
        Returns:
            关键词集合
        """
        # 简单的关键词提取：去除停用词，提取重要名词和动词
        stopwords = {
            "的", "了", "是", "在", "我", "有", "和", "就", "不", "人", "都", "一", "一个", "上", "也", "很",
            "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好", "自己", "这", "that", "this", "is", "are",
            "the", "and", "to", "of", "in", "a", "an", "for", "with", "on", "at", "by", "we", "you", "it", "they",
            "he", "she", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did"
        }
        
        # 去除标点符号和数字
        text = re.sub(r'[\\p{P}\d]', ' ', text.lower())
        
        # 分词并去除停用词
        words = [word for word in text.split() if word and word not in stopwords and len(word) > 1]
        
        return set(words)
    
    def _has_extraneous_info(self, answer: str, context: str) -> bool:
        """检查回答是否包含上下文外的信息
        
        Args:
            answer: LLM生成的回答
            context: 提供的上下文
        
        Returns:
            是否包含上下文外的信息
        """
        # 简单检查：如果回答包含上下文没有的长句子，可能存在幻觉
        answer_sentences = [s.strip() for s in re.split(r'[.!?。！？]', answer) if s.strip()]
        context_lower = context.lower()
        
        for sentence in answer_sentences:
            if len(sentence) > 50:  # 检查较长的句子
                sentence_lower = sentence.lower()
                # 如果句子中没有足够的关键词在上下文中，可能是幻觉
                sentence_keywords = self._extract_keywords(sentence)
                if sentence_keywords:
                    context_has_keywords = [kw in context_lower for kw in sentence_keywords]
                    if sum(context_has_keywords) < len(context_has_keywords) * 0.5:
                        return True
        
        return False
    
    def validate_response(self, response: Dict[str, Any], context: str) -> Dict[str, Any]:
        """验证完整响应
        
        Args:
            response: LLM生成的完整响应
            context: 提供的上下文
        
        Returns:
            验证结果
        """
        answer = response.get("answer", "")
        citations = response.get("citations", [])
        
        # 检查回答
        hallucination_check = self.check_hallucination(answer, context)
        
        # 检查引用
        citation_check = self._validate_citations(citations, context)
        
        # 综合结果 - 如果不是严格模式，只要有关键词匹配就认为有效
        if self.strict_mode:
            is_valid = not hallucination_check["is_hallucination"] and citation_check["is_valid"]
        else:
            # 宽松模式：只要置信度大于0.1就认为有效
            is_valid = hallucination_check["confidence"] >= 0.1
        
        return {
            "is_valid": is_valid,
            "hallucination_check": hallucination_check,
            "citation_check": citation_check,
            "suggestion": "响应有效" if is_valid else "响应包含幻觉或无效引用"
        }
    
    def _validate_citations(self, citations: List[Dict[str, Any]], context: str) -> Dict[str, Any]:
        """验证引用是否有效
        
        Args:
            citations: 引用列表
            context: 提供的上下文
        
        Returns:
            引用验证结果
        """
        if not citations:
            return {
                "is_valid": True,
                "explanation": "无引用，跳过验证"
            }
        
        # 检查每个引用是否在上下文中存在
        invalid_citations = []
        for i, citation in enumerate(citations):
            cited_content = citation.get("content", "")
            if cited_content and cited_content not in context:
                invalid_citations.append(i)
        
        is_valid = len(invalid_citations) == 0
        
        return {
            "is_valid": is_valid,
            "invalid_citations": invalid_citations,
            "explanation": f"{len(invalid_citations)}个引用无效，未在上下文中找到对应内容"
        }
    
    def get_safe_response(self, query: str) -> Dict[str, Any]:
        """获取安全的兜底响应
        
        Args:
            query: 用户查询
        
        Returns:
            安全的响应
        """
        return {
            "answer": f"抱歉，我无法基于提供的信息回答关于 '{query}' 的问题。请提供更多相关上下文或尝试其他问题。",
            "citations": [],
            "is_safe_mode": True,
            "explanation": "检测到可能的幻觉，已切换到安全模式"
        }
