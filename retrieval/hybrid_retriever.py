# 混合检索器（父子块检索）
from typing import List, Dict, Any, Optional
from .rrf_fusion import RRFusion
from .sqlite_index import SQLiteIndex
from ..infra.vector_store import VectorStore

class HybridRetriever:
    """混合检索器，结合密集检索和稀疏检索，并使用RRF融合结果"""
    
    def __init__(self, vector_store: VectorStore, sqlite_index: SQLiteIndex):
        """初始化混合检索器
        
        Args:
            vector_store: 向量存储实例
            sqlite_index: SQLite索引实例
        """
        self.vector_store = vector_store
        self.sqlite_index = sqlite_index
        self.rrf = RRFusion()
    
    def dense_retrieve(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """密集检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
        
        Returns:
            密集检索结果
        """
        # 使用向量存储进行相似度搜索
        results = self.vector_store.search(query, top_k=top_k)
        
        # 为结果添加来源信息和id
        for i, result in enumerate(results):
            result['id'] = result.get('id', f"dense_{i}")
            result['retrieval_type'] = 'dense'
        
        return results
    
    def sparse_retrieve(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """稀疏检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
        
        Returns:
            稀疏检索结果
        """
        # 使用SQLite索引进行文本搜索
        results = self.sqlite_index.search_chunks(query, limit=top_k)
        
        # 为结果添加检索类型
        for result in results:
            result['retrieval_type'] = 'sparse'
        
        return results
    
    def hybrid_retrieve(self, query: str, top_k: int = 10, use_rrf: bool = True) -> List[Dict[str, Any]]:
        """混合检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            use_rrf: 是否使用RRF融合
        
        Returns:
            混合检索结果
        """
        # 分别进行密集检索和稀疏检索
        dense_results = self.dense_retrieve(query, top_k=top_k * 2)  # 获取更多结果用于融合
        sparse_results = self.sparse_retrieve(query, top_k=top_k * 2)
        
        if use_rrf:
            # 使用RRF融合结果
            fused_results = self.rrf.fuse_with_scores(dense_results, sparse_results)
            # 返回前top_k个结果
            return fused_results[:top_k]
        else:
            # 简单合并结果（去重）
            merged = {}
            for result in dense_results + sparse_results:
                doc_id = result['id']
                if doc_id not in merged:
                    merged[doc_id] = result
            
            # 简单排序并返回
            return list(merged.values())[:top_k]
    
    def retrieve_with_context(self, query: str, top_k: int = 5, max_context_level: int = 2) -> List[Dict[str, Any]]:
        """检索结果并添加父级上下文
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            max_context_level: 向上查找的父级层数
        
        Returns:
            带有上下文的检索结果
        """
        # 执行混合检索
        results = self.hybrid_retrieve(query, top_k=top_k)
        
        # 为每个结果添加上下文
        results_with_context = []
        for result in results:
            chunk_id = result.get('id')
            if chunk_id:
                # 获取父级上下文
                context = self.sqlite_index.get_parent_context(chunk_id, max_level=max_context_level)
                result_with_context = {
                    **result,
                    'parent_chunks': context['parent_chunks'],
                    'full_context': context['full_context'],
                    'retrieval_score': result.get('score', 0.0)
                }
                results_with_context.append(result_with_context)
        
        return results_with_context
    
    def retrieve_by_source(self, source: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """根据来源检索
        
        Args:
            source: 来源标识
            top_k: 返回结果数量
        
        Returns:
            检索结果
        """
        return self.sqlite_index.get_chunks_by_source(source, limit=top_k)
