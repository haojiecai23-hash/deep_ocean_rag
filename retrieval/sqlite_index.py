# SQLite键值回表功能
import sqlite3
import json
from typing import List, Dict, Any, Optional
import os

class SQLiteIndex:
    """SQLite 键值回表，用于建立父子块关联，解决细粒度匹配与全局上下文丢失的矛盾"""
    
    def __init__(self, db_path: Optional[str] = None):
        """初始化 SQLite 索引"""
        self.db_path = db_path or os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "chunk_index.db")
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        # 确保数据库目录存在
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        # 连接数据库
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        
        # 创建块表
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY,
            text TEXT NOT NULL,
            parent_id TEXT,
            source TEXT NOT NULL,
            page_num INTEGER,
            level INTEGER,
            title TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # 创建索引
        self.cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_parent_id ON chunks(parent_id)
        ''')
        
        self.cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_source ON chunks(source)
        ''')
        
        self.cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_page_num ON chunks(page_num)
        ''')
        
        self.conn.commit()
    
    def add_chunk(self, chunk_id: str, text: str, parent_id: Optional[str] = None,
                  source: str = "", page_num: Optional[int] = None, level: int = 0,
                  title: Optional[str] = None, metadata: Optional[Dict] = None):
        """添加块到索引"""
        metadata_str = json.dumps(metadata) if metadata else "{}"
        
        self.cursor.execute('''
        INSERT OR REPLACE INTO chunks (id, text, parent_id, source, page_num, level, title, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (chunk_id, text, parent_id, source, page_num, level, title, metadata_str))
        
        self.conn.commit()
    
    def add_chunks(self, chunks: List[Dict[str, Any]], source: str = ""):
        """批量添加块"""
        values = []
        for chunk in chunks:
            chunk_id = chunk.get("id", f"chunk_{len(values)}")
            text = chunk.get("text", "")
            parent_id = chunk.get("parent_id")
            page_num = chunk.get("page_num")
            level = chunk.get("level", 0)
            title = chunk.get("title")
            metadata = chunk.get("metadata", {})
            metadata_str = json.dumps(metadata)
            
            values.append((chunk_id, text, parent_id, source, page_num, level, title, metadata_str))
        
        self.cursor.executemany('''
        INSERT OR REPLACE INTO chunks (id, text, parent_id, source, page_num, level, title, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', values)
        
        self.conn.commit()
    
    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """根据 ID 获取块"""
        self.cursor.execute('''
        SELECT id, text, parent_id, source, page_num, level, title, metadata FROM chunks WHERE id = ?
        ''', (chunk_id,))
        
        row = self.cursor.fetchone()
        if not row:
            return None
        
        id, text, parent_id, source, page_num, level, title, metadata_str = row
        metadata = json.loads(metadata_str)
        
        return {
            "id": id,
            "text": text,
            "parent_id": parent_id,
            "source": source,
            "page_num": page_num,
            "level": level,
            "title": title,
            "metadata": metadata
        }
    
    def get_parent_context(self, chunk_id: str, max_level: int = 2) -> Dict[str, Any]:
        """获取块的父级上下文"""
        chunk = self.get_chunk(chunk_id)
        if not chunk:
            return {"error": "块不存在"}
        
        context = {
            "current_chunk": chunk,
            "parent_chunks": [],
            "full_context": chunk["text"]
        }
        
        current_id = chunk_id
        current_level = 0
        
        # 向上查找父块，最多查找 max_level 层
        while current_level < max_level:
            current_chunk = self.get_chunk(current_id)
            if not current_chunk or not current_chunk["parent_id"]:
                break
            
            parent_id = current_chunk["parent_id"]
            parent_chunk = self.get_chunk(parent_id)
            
            if parent_chunk:
                context["parent_chunks"].append(parent_chunk)
                # 将父块文本添加到完整上下文的前面
                context["full_context"] = f"{parent_chunk['text']}\n\n{context['full_context']}"
                current_id = parent_id
                current_level += 1
            else:
                break
        
        return context
    
    def get_children_chunks(self, parent_id: str) -> List[Dict[str, Any]]:
        """获取父块的所有子块"""
        self.cursor.execute('''
        SELECT id, text, parent_id, source, page_num, level, title, metadata FROM chunks WHERE parent_id = ?
        ''', (parent_id,))
        
        children = []
        for row in self.cursor.fetchall():
            id, text, parent_id, source, page_num, level, title, metadata_str = row
            metadata = json.loads(metadata_str)
            
            children.append({
                "id": id,
                "text": text,
                "parent_id": parent_id,
                "source": source,
                "page_num": page_num,
                "level": level,
                "title": title,
                "metadata": metadata
            })
        
        return children
    
    def search_chunks(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """改进的文本搜索，支持术语映射、灵活匹配和增强的相关性评分"""
        from deep_ocean_rag.infra.term_mapping import TermMapping
        
        # 初始化术语映射
        term_mapper = TermMapping()
        
        # 扩展查询，包含所有可能的术语变体
        expanded_queries = term_mapper.expand_terms(query_text)
        mapped_queries = term_mapper.map_query(query_text)
        all_queries = list(set(expanded_queries + mapped_queries))
        
        # 构建搜索查询
        results = []
        
        # 对每个扩展查询执行搜索
        for i, query in enumerate(all_queries):
            if not query.strip():
                continue
            
            # 使用 LIKE 进行文本匹配，支持标题、文本和元数据
            search_pattern = f"%{query}%"
            
            self.cursor.execute('''
            SELECT id, text, parent_id, source, page_num, level, title, metadata FROM chunks
            WHERE title LIKE ? OR text LIKE ? OR metadata LIKE ?
            ''', (search_pattern, search_pattern, search_pattern))
            
            # 处理结果
            for row in self.cursor.fetchall():
                id, text, parent_id, source, page_num, level, title, metadata_str = row
                metadata = json.loads(metadata_str)
                
                # 计算相关性分数
                relevance_score = self._calculate_relevance(text, title, metadata_str, query, i)
                
                result = {
                    "id": id,
                    "text": text,
                    "parent_id": parent_id,
                    "source": source,
                    "page_num": page_num,
                    "level": level,
                    "title": title,
                    "metadata": metadata,
                    "relevance_score": relevance_score,
                    "matched_query": query,
                    "match_type": "title" if query.lower() in (title.lower() if title else '') else "content"
                }
                
                results.append(result)
        
        # 去重 - 按id去重，保留最高分
        unique_results = {}
        for result in results:
            doc_id = result["id"]
            if doc_id not in unique_results or result["relevance_score"] > unique_results[doc_id]["relevance_score"]:
                unique_results[doc_id] = result
        
        # 按相关性排序
        sorted_results = sorted(unique_results.values(), key=lambda x: x["relevance_score"], reverse=True)
        
        # 返回前limit个结果
        return sorted_results[:limit]
    
    def _calculate_relevance(self, text: str, title: str, metadata_str: str, query: str, query_rank: int) -> float:
        """计算相关性分数，考虑更多因素"""
        # 基础分数 - 原始查询优先级更高
        base_score = 1.0 / (query_rank + 1)
        
        # 匹配类型分数 - 标题匹配 > 文本匹配 > 元数据匹配
        title_lower = title.lower() if title else ''
        text_lower = text.lower() if text else ''
        metadata_lower = metadata_str.lower() if metadata_str else ''
        query_lower = query.lower()
        
        match_type_score = 1.0
        if query_lower in title_lower:
            match_type_score = 3.0  # 标题匹配权重最高
        elif query_lower in text_lower:
            match_type_score = 2.0  # 文本匹配权重次之
        elif query_lower in metadata_lower:
            match_type_score = 1.5  # 元数据匹配权重较低
        
        # 匹配数量分数 - 匹配次数越多，分数越高
        title_matches = title_lower.count(query_lower) if title_lower else 0
        text_matches = text_lower.count(query_lower) if text_lower else 0
        metadata_matches = metadata_lower.count(query_lower) if metadata_lower else 0
        total_matches = title_matches + text_matches + metadata_matches
        count_score = 1.0 + (total_matches * 0.2)
        
        # 文本长度分数 - 适中的文本长度更可能包含相关信息
        text_length = len(text) if text else 0
        if text_length == 0:
            length_score = 0.5
        elif text_length < 100:
            length_score = 0.8  # 太短的文本可能信息不完整
        elif text_length > 2000:
            length_score = 0.8  # 太长的文本可能包含不相关信息
        else:
            length_score = 1.2  # 适中长度的文本最优
        
        # 学术章节分数 - 重要章节权重更高
        metadata = json.loads(metadata_str) if metadata_str else {}
        academic_section = metadata.get('academic_section', 'unknown')
        section_score = 1.0
        important_sections = ['abstract', 'introduction', 'method', 'result', 'discussion', 'conclusion']
        if academic_section in important_sections:
            section_score = 1.5
        
        # 数学公式分数 - 如果查询包含数学相关术语，包含公式的块权重更高
        contains_math = metadata.get('contains_math', False)
        math_terms = ['formula', 'equation', 'model', 'equation', 'theorem', 'proof']
        math_query = any(term in query_lower for term in math_terms)
        math_score = 1.5 if (math_query and contains_math) else 1.0
        
        # 综合分数
        relevance_score = base_score * match_type_score * count_score * length_score * section_score * math_score
        
        return relevance_score
    
    def get_chunks_by_source(self, source: str, limit: int = 100) -> List[Dict[str, Any]]:
        """根据来源获取块"""
        self.cursor.execute('''
        SELECT id, text, parent_id, source, page_num, level, title, metadata FROM chunks
        WHERE source = ?
        LIMIT ?
        ''', (source, limit))
        
        results = []
        for row in self.cursor.fetchall():
            id, text, parent_id, source, page_num, level, title, metadata_str = row
            metadata = json.loads(metadata_str)
            
            results.append({
                "id": id,
                "text": text,
                "parent_id": parent_id,
                "source": source,
                "page_num": page_num,
                "level": level,
                "title": title,
                "metadata": metadata
            })
        
        return results
    
    def close(self):
        """关闭数据库连接"""
        self.conn.close()
    
    def __del__(self):
        """析构函数，确保数据库连接关闭"""
        try:
            self.conn.close()
        except:
            pass
