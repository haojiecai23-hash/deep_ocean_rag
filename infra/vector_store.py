# 向量存储管理（轻量级，专注内存和召回率）
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import numpy as np

class VectorStore:
    """轻量级向量存储，专注内存和召回率"""
    
    def __init__(self, config: Any):
        """初始化向量存储
        
        Args:
            config: 配置实例
        """
        self.config = config
        # 使用多语言模型，支持中英文跨语言语义匹配
        # all-MiniLM-L6-v2 仅支持英文，中文查询匹配英文文档效果差
        self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        self.vectors = []
        self.metadata = []
        self.chunks = []
    
    def add_chunks(self, chunks: List[Dict[str, Any]]):
        """添加块到向量存储
        
        Args:
            chunks: 块列表
        """
        # 提取文本
        texts = [chunk.get('text', '') for chunk in chunks]
        
        # 生成向量
        vectors = self.model.encode(texts)
        
        # 添加到存储
        for i, vector in enumerate(vectors):
            self.vectors.append(vector)
            self.metadata.append(chunks[i].get('metadata', {}))
            self.chunks.append(chunks[i])
    
    def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """搜索相似向量
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
        
        Returns:
            搜索结果
        """
        # 生成查询向量
        query_vector = self.model.encode([query])[0]
        
        # 计算相似度
        similarities = []
        for i, vector in enumerate(self.vectors):
            similarity = np.dot(query_vector, vector) / (np.linalg.norm(query_vector) * np.linalg.norm(vector))
            similarities.append((similarity, i))
        
        # 排序并返回结果
        similarities.sort(reverse=True)
        results = []
        
        for similarity, index in similarities[:top_k]:
            result = {
                **self.chunks[index],
                'score': similarity
            }
            results.append(result)
        
        return results
    
    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取块
        
        Args:
            chunk_id: 块ID
        
        Returns:
            块信息
        """
        for chunk in self.chunks:
            if chunk.get('id') == chunk_id:
                return chunk
        return None
    
    def clear(self):
        """清空向量存储"""
        self.vectors = []
        self.metadata = []
        self.chunks = []
    
    def __len__(self):
        """返回存储的向量数量"""
        return len(self.vectors)
