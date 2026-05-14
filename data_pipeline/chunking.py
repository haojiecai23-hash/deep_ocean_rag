# Markdown标题结构化切分
import re
import uuid
from typing import List, Dict, Any

class MarkdownChunking:
    """Markdown标题结构化切分器，根据标题层次切分文本，增强学术论文结构化支持"""
    
    def __init__(self, config):
        """初始化分块器"""
        self.config = config
        self.max_chunk_size = config.get("data_pipeline.chunking.max_chunk_size", 1000)
        self.overlap = config.get("data_pipeline.chunking.overlap", 100)
        self.chunk_strategy = config.get("data_pipeline.chunking.strategy", "markdown_title")
        self._title_pattern = re.compile(r'^(#{1,6})\s+(.*)$')
        # 学术论文特殊章节模式
        self._academic_sections = {
            'abstract': ['摘要', 'Abstract'],
            'introduction': ['引言', 'Introduction', 'INTRODUCTION'],
            'method': ['方法', 'Method', 'Methods', 'METHODOLOGY', 'Methodology', '方法学'],
            'result': ['结果', 'Results', 'RESULT', 'Results and Discussion'],
            'discussion': ['讨论', 'Discussion', 'DISCUSSION'],
            'conclusion': ['结论', 'Conclusion', 'CONCLUSION'],
            'reference': ['参考文献', 'References', 'REFERENCES', 'Bibliography'],
            'acknowledgement': ['致谢', 'Acknowledgements', 'ACKNOWLEDGEMENTS']
        }
        # 数学公式模式
        self._math_pattern = re.compile(r'\$(.*?)\$|\\\[(.*?)\\\]|\\\((.*?)\\\)')
    
    def chunk(self, markdown_text: str, source: str = "") -> List[Dict[str, Any]]:
        """将 Markdown 文本按标题结构切分为块，支持纯文本回退"""
        if not markdown_text:
            return []
        
        try:
            # 解析 Markdown 结构
            doc_structure = self._parse_markdown_structure(markdown_text)
            
            # 生成结构化块
            chunks = self._generate_structured_chunks(doc_structure)
            
            # 如果生成了有效的块，返回结果
            if chunks:
                # 为每个块生成唯一ID并添加来源信息
                processed_chunks = []
                for i, chunk in enumerate(chunks):
                    # 生成唯一块ID
                    chunk_id = f"{source}_chunk_{str(uuid.uuid4())[:8]}" if source else f"chunk_{str(uuid.uuid4())[:8]}"
                    chunk['id'] = chunk_id
                    chunk['chunk_index'] = i
                    chunk['total_chunks'] = len(chunks)
                    chunk['contains_math'] = bool(self._math_pattern.search(chunk.get('text', '')))
                    
                    # 添加来源信息
                    if source:
                        chunk['source'] = source
                    
                    # 检测学术章节类型
                    chunk['academic_section'] = self._detect_academic_section(chunk.get('title', ''))
                    
                    processed_chunks.append(chunk)
                
                # 建立父子块关系
                return self._build_parent_child_relationships(processed_chunks)
        except Exception as e:
            print(f"Markdown标题切分失败，回退到普通切分: {e}")
        
        # 回退到普通文本切分
        print(f"📌 检测到纯文本或Markdown解析失败，使用普通文本切分")
        return self.chunk_plain_text(markdown_text, source=source)
    
    def _parse_markdown_structure(self, markdown_text: str) -> Dict:
        """解析 Markdown 文本的标题结构"""
        lines = markdown_text.split('\n')
        structure = {
            "type": "root",
            "content": [],
            "children": [],
            "level": 0
        }
        
        # 标题栈，用于跟踪当前的标题层次
        title_stack = [structure]
        
        for line in lines:
            line = line.rstrip()
            title_match = self._title_pattern.match(line)
            
            if title_match:
                # 处理标题行
                hashes, title_text = title_match.groups()
                level = len(hashes)
                
                # 弹出栈中比当前标题等级高或相等的标题
                while len(title_stack) > level:
                    title_stack.pop()
                
                # 创建新标题节点
                new_title = {
                    "type": "title",
                    "level": level,
                    "content": [title_text],
                    "children": [],
                    "title": title_text
                }
                
                # 添加到父节点的子节点列表
                title_stack[-1]["children"].append(new_title)
                # 将新标题推入栈
                title_stack.append(new_title)
            else:
                # 处理普通文本行，添加到当前标题的内容中
                if line:  # 跳过空行
                    title_stack[-1]["content"].append(line)
        
        return structure
    
    # 页码标题正则：匹配 PyMuPDF 生成的 "第 N 页" 标题
    # 第119行
    _PAGE_TITLE_RE = re.compile(r'^#+\s*第\s*(\d+)\s*页$')

    def _generate_structured_chunks(self, doc_structure: Dict) -> List[Dict[str, Any]]:
        """从文档结构生成结构化块"""
        chunks = []
        self._traverse_structure(doc_structure, chunks, parent_titles=[], current_page_num=None)
        return chunks

    def _traverse_structure(self, node: Dict, chunks: List, parent_titles: List[str],
                             current_page_num=None):
        """遍历文档结构，生成结构化块，传递当前页码"""
        if node["type"] == "title":
            # 检测页码标题 (# 第 X 页)，提取页码并向下传递
            page_match = self._PAGE_TITLE_RE.match(node["title"].strip())
            if page_match:
                current_page_num = int(page_match.group(1))

            current_titles = parent_titles + [node["title"]]
            content_lines = node["content"]

            current_chunk = []
            current_size = 0

            for line in content_lines:
                line_size = len(line)

                if current_size + line_size > self.max_chunk_size:
                    if current_chunk:
                        chunk_text = '\n'.join(current_chunk)
                        chunks.append({
                            "text": chunk_text,
                            "type": "chunk",
                            "parent_titles": current_titles,
                            "title": node["title"],
                            "level": node["level"],
                            "page_num": current_page_num,
                        })

                    current_chunk = current_chunk[-self.overlap:] if len(current_chunk) > self.overlap else []
                    current_size = sum(len(l) for l in current_chunk)

                current_chunk.append(line)
                current_size += line_size

            if current_chunk:
                chunk_text = '\n'.join(current_chunk)
                chunks.append({
                    "text": chunk_text,
                    "type": "chunk",
                    "parent_titles": current_titles,
                    "title": node["title"],
                    "level": node["level"],
                    "page_num": current_page_num,
                })

            # 递归处理子节点，继续传递当前页码
            for child in node["children"]:
                self._traverse_structure(child, chunks, current_titles, current_page_num)
        elif node["type"] == "root":
            for child in node["children"]:
                self._traverse_structure(child, chunks, parent_titles, current_page_num)
    
    def _detect_academic_section(self, title: str) -> str:
        """检测学术章节类型"""
        if not title:
            return "unknown"
        
        title_lower = title.lower()
        for section_type, keywords in self._academic_sections.items():
            for keyword in keywords:
                if keyword.lower() in title_lower or title_lower in keyword.lower():
                    return section_type
        return "unknown"
    
    def _build_parent_child_relationships(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """建立父子块关系"""
        if not chunks:
            return chunks
        
        # 按层级排序
        chunks.sort(key=lambda x: x.get('level', 0))
        
        # 构建层级映射表
        level_map = {}
        for chunk in chunks:
            level = chunk.get('level', 0)
            if level not in level_map:
                level_map[level] = []
            level_map[level].append(chunk)
        
        # 为每个块找到父块
        for i, chunk in enumerate(chunks):
            current_level = chunk.get('level', 0)
            if current_level > 0:
                # 查找同一父标题下的上级块
                parent_candidates = [c for c in chunks[:i] if c.get('level', 0) == current_level - 1]
                if parent_candidates:
                    # 找到最近的父级块
                    chunk['parent_id'] = parent_candidates[-1]['id']
        
        return chunks
    
    def chunk_plain_text(self, text: str, source: str = "") -> List[Dict[str, Any]]:
        """处理纯文本（非 Markdown）的切分，支持元数据"""
        chunks = []
        
        if not text:
            return chunks
        
        total_length = len(text)
        
        if total_length <= self.max_chunk_size:
            # 生成唯一块ID
            chunk_id = f"{source}_chunk_{str(uuid.uuid4())[:8]}" if source else f"chunk_{str(uuid.uuid4())[:8]}"
            chunks.append({
                "id": chunk_id,
                "text": text,
                "type": "chunk",
                "parent_titles": [],
                "title": "纯文本块",
                "level": 0,
                "source": source,
                "chunk_index": 0,
                "total_chunks": 1,
                "contains_math": bool(self._math_pattern.search(text)),
                "academic_section": "unknown"
            })
            return chunks
        
        # 改进的滑动窗口切分，添加元数据
        start = 0
        chunk_id = 0
        total_chunks = len(text) // (self.max_chunk_size - self.overlap) + 1
        
        while start < total_length:
            end = start + self.max_chunk_size
            chunk_text = text[start:end]
            
            # 生成唯一块ID
            unique_id = f"{source}_chunk_{str(uuid.uuid4())[:8]}" if source else f"chunk_{str(uuid.uuid4())[:8]}"
            
            chunks.append({
                "id": unique_id,
                "text": chunk_text,
                "type": "chunk",
                "parent_titles": [],
                "title": "纯文本块",
                "level": 0,
                "source": source,
                "chunk_index": chunk_id,
                "total_chunks": total_chunks,
                "contains_math": bool(self._math_pattern.search(chunk_text)),
                "academic_section": "unknown"
            })
            
            # 移动窗口，包含重叠
            start += (self.max_chunk_size - self.overlap)
            chunk_id += 1
        
        return chunks
