# RRF融合算法
from typing import List, Dict, Any

class RRFusion:
    """Reciprocal Rank Fusion (RRF) 算法实现，用于融合不同检索方法的结果"""
    
    def __init__(self, k: int = 60):
        """初始化RRF融合器
        
        Args:
            k: RRF参数，默认值为60
        """
        self.k = k
    
    def fuse_rankings(self, rankings: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """融合多个排名结果
        
        Args:
            rankings: 多个检索排名结果的列表，每个结果包含一个文档列表
            每个文档需要包含唯一标识符（id字段）
        
        Returns:
            融合后的排序结果
        """
        # 计算每个文档的RRF分数
        rrf_scores = {}
        
        # 遍历每个排名结果
        for ranking in rankings:
            # 遍历排名中的每个文档，记录其排名位置
            for rank, doc in enumerate(ranking, 1):
                doc_id = doc.get('id', f"doc_{rank}")
                # 计算RRF分数：1/(k + rank)
                score = 1.0 / (self.k + rank)
                
                # 累加分数
                if doc_id in rrf_scores:
                    rrf_scores[doc_id]['score'] += score
                else:
                    # 保存文档信息和分数
                    rrf_scores[doc_id] = {
                        'doc': doc,
                        'score': score
                    }
        
        # 根据分数排序
        fused_results = sorted(
            rrf_scores.values(),
            key=lambda x: x['score'],
            reverse=True
        )
        
        # 提取排序后的文档列表
        return [item['doc'] for item in fused_results]
    
    def fuse_with_scores(self, dense_results: List[Dict[str, Any]], 
                        sparse_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """融合密集检索和稀疏检索结果
        
        Args:
            dense_results: 密集检索结果
            sparse_results: 稀疏检索结果
        
        Returns:
            融合后的结果
        """
        return self.fuse_rankings([dense_results, sparse_results])
    
    def get_rrf_score(self, rank: int) -> float:
        """计算单个文档的RRF分数
        
        Args:
            rank: 文档排名
            
        Returns:
            RRF分数
        """
        return 1.0 / (self.k + rank)
