#!/usr/bin/env python3
# 检索调试脚本，用于检查检索功能是否正常工作

import os
import sys
import json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deep_ocean_rag.retrieval.sqlite_index import SQLiteIndex
from deep_ocean_rag.infra.config import Config
from deep_ocean_rag.infra.logging_config import init_logging, get_logger

# 初始化日志系统
init_logging()
logger = get_logger(__name__)

# 延迟导入，避免依赖问题
HybridRetriever = None
VectorStore = None
TermMapping = None
MarkdownChunking = None
PDFParser = None

# 尝试导入所有可能的依赖
try:
    from deep_ocean_rag.infra.vector_store import VectorStore
    logger.info("✅ 成功导入VectorStore")
except ImportError as e:
    logger.warning(f"⚠️  跳过VectorStore导入（缺少依赖）: {e}")

try:
    from deep_ocean_rag.retrieval.hybrid_retriever import HybridRetriever
    logger.info("✅ 成功导入HybridRetriever")
except ImportError as e:
    logger.warning(f"⚠️  跳过HybridRetriever导入（缺少依赖）: {e}")

try:
    from deep_ocean_rag.infra.term_mapping import TermMapping
    logger.info("✅ 成功导入TermMapping")
except ImportError as e:
    logger.warning(f"⚠️  跳过TermMapping导入（缺少依赖）: {e}")

try:
    from deep_ocean_rag.data_pipeline.chunking import MarkdownChunking
    logger.info("✅ 成功导入MarkdownChunking")
except ImportError as e:
    logger.warning(f"⚠️  跳过MarkdownChunking导入（缺少依赖）: {e}")

try:
    from deep_ocean_rag.data_pipeline.pdf_parser import PDFParser
    logger.info("✅ 成功导入PDFParser")
except ImportError as e:
    logger.warning(f"⚠️  跳过PDFParser导入（缺少依赖）: {e}")

class EnhancedRetrievalDebugger:
    """增强版检索调试器"""
    
    def __init__(self, config):
        self.config = config
        self.sqlite_index = SQLiteIndex()
        # 初始化向量存储（如果可用）
        self.vector_store = None
        if VectorStore:
            try:
                self.vector_store = VectorStore(config)
                logger.info("✅ 向量存储初始化成功")
            except Exception as e:
                logger.error(f"⚠️  向量存储初始化失败: {e}")
                self.vector_store = None
        else:
            logger.warning("⚠️  向量存储不可用（缺少依赖）")
            self.vector_store = None
        
        # 初始化术语映射（如果可用）
        self.term_mapper = None
        if TermMapping:
            try:
                self.term_mapper = TermMapping()
                logger.info("✅ 术语映射初始化成功")
            except Exception as e:
                logger.error(f"⚠️  术语映射初始化失败: {e}")
                self.term_mapper = None
        else:
            logger.warning("⚠️  术语映射不可用（缺少依赖）")
            self.term_mapper = None
    
    def check_sqlite_index(self):
        """检查SQLite索引中的块，增强版"""
        print(f"\n{'='*60}")
        print("🔍 检查SQLite索引")
        print(f"{'='*60}")
        
        # 1. 检查总块数
        print("\n1. 📊 统计SQLite索引中的块")
        # 使用空查询获取所有块
        all_chunks = self.sqlite_index.search_chunks("", limit=1000)
        print(f"   总块数: {len(all_chunks)}")
        logger.info(f"SQLite索引中共有 {len(all_chunks)} 个块")
        
        if not all_chunks:
            print("❌ SQLite索引中没有块，处理流程可能有问题")
            logger.error("SQLite索引中没有块，处理流程可能有问题")
            return False
        
        # 2. 检查块的元数据
        print("\n2. 🧐 检查块的元数据")
        sample_chunk = all_chunks[0]
        print(f"   块ID: {sample_chunk.get('id')}")
        print(f"   来源: {sample_chunk.get('source')}")
        print(f"   文本长度: {len(sample_chunk.get('text', ''))}")
        print(f"   包含的字段: {list(sample_chunk.keys())}")
        logger.info(f"块包含的字段: {list(sample_chunk.keys())}")
        
        # 3. 按来源统计块数
        print("\n3. 📋 按来源统计块数")
        source_stats = {}
        level_stats = {}
        academic_section_stats = {}
        
        for chunk in all_chunks:
            # 按来源统计
            source = chunk.get('source', '未知')
            source_stats[source] = source_stats.get(source, 0) + 1
            
            # 按层级统计
            level = chunk.get('level', 0)
            level_stats[level] = level_stats.get(level, 0) + 1
            
            # 按学术章节统计
            section = chunk.get('academic_section', 'unknown')
            academic_section_stats[section] = academic_section_stats.get(section, 0) + 1
        
        # 输出来源统计
        for source, count in source_stats.items():
            print(f"   {source}: {count} 块")
        logger.info(f"按来源统计: {source_stats}")
        
        # 输出层级统计
        print("\n4. 📊 按层级统计块数")
        for level, count in sorted(level_stats.items()):
            print(f"   层级 {level}: {count} 块")
        logger.info(f"按层级统计: {level_stats}")
        
        # 输出学术章节统计
        print("\n5. 📚 按学术章节统计块数")
        for section, count in academic_section_stats.items():
            if section != 'unknown':
                print(f"   {section}: {count} 块")
        logger.info(f"按学术章节统计: {academic_section_stats}")
        
        # 6. 检查包含数学公式的块
        print("\n6. 🔢 数学公式统计")
        math_chunks = [chunk for chunk in all_chunks if chunk.get('contains_math', False)]
        print(f"   包含数学公式的块数: {len(math_chunks)} ({len(math_chunks)/len(all_chunks)*100:.1f}%)")
        logger.info(f"包含数学公式的块数: {len(math_chunks)} ({len(math_chunks)/len(all_chunks)*100:.1f}%)")
        
        # 7. 打印前几个块的内容
        print("\n7. 📝 显示前3个块的内容")
        for i, chunk in enumerate(all_chunks[:3]):
            print(f"\n   块 {i+1}:")
            print(f"   来源: {chunk.get('source')}")
            print(f"   章节类型: {chunk.get('academic_section', 'unknown')}")
            print(f"   内容: {chunk.get('text', '')[:150]}...")
        
        return True
    
    def test_retrieval(self, query, debug=False):
        """测试检索功能，增强版"""
        print(f"\n{'='*60}")
        print(f"🔍 测试检索: '{query}'")
        print(f"{'='*60}")
        logger.info(f"开始测试检索: '{query}'")
        
        # 1. 测试术语映射（如果可用）
        if self.term_mapper:
            print("\n1. 🔤 测试术语映射")
            expanded_terms = self.term_mapper.expand_terms(query)
            mapped_queries = self.term_mapper.map_query(query)
            best_matches = self.term_mapper.get_best_matches(query)
            print(f"   扩展术语: {expanded_terms}")
            print(f"   映射查询: {mapped_queries}")
            print(f"   最佳匹配: {best_matches}")
            logger.info(f"查询 '{query}' 的扩展术语: {expanded_terms}")
        
        # 2. 测试SQLite搜索
        print("\n2. 🔍 测试SQLite搜索")
        sqlite_results = self.sqlite_index.search_chunks(query, limit=10)
        print(f"   SQLite搜索结果数: {len(sqlite_results)}")
        logger.info(f"SQLite搜索 '{query}' 找到 {len(sqlite_results)} 个结果")
        
        if sqlite_results:
            for i, result in enumerate(sqlite_results[:3]):
                print(f"   \n   结果 {i+1}:")
                print(f"   来源: {result.get('source')}")
                print(f"   匹配度: {result.get('relevance_score', 0):.4f}")
                print(f"   匹配查询: {result.get('matched_query')}")
                print(f"   内容: {result.get('text', '')[:150]}...")
        else:
            print("   ❌ SQLite搜索没有返回结果")
        
        # 3. 测试向量搜索（如果可用）
        if self.vector_store:
            print("\n3. 📊 测试向量搜索")
            vector_results = self.vector_store.search(query, top_k=10)
            print(f"   向量搜索结果数: {len(vector_results)}")
            logger.info(f"向量搜索 '{query}' 找到 {len(vector_results)} 个结果")
            
            if vector_results:
                for i, result in enumerate(vector_results[:3]):
                    print(f"   \n   结果 {i+1}:")
                    print(f"   来源: {result.get('source', '未知')}")
                    print(f"   相似度: {result.get('score', 0):.4f}")
                    print(f"   内容: {result.get('text', '')[:150]}...")
        
        # 4. 测试上下文检索（如果可用）
        print("\n4. 🌐 测试上下文检索")
        if HybridRetriever:
            try:
                hybrid_retriever = HybridRetriever(self.vector_store, self.sqlite_index)
                
                # 测试混合检索
                hybrid_results = hybrid_retriever.hybrid_retrieve(query, top_k=10)
                print(f"   混合检索结果数: {len(hybrid_results)}")
                logger.info(f"混合检索 '{query}' 找到 {len(hybrid_results)} 个结果")
                
                if hybrid_results:
                    for i, result in enumerate(hybrid_results[:3]):
                        print(f"   \n   结果 {i+1}:")
                        print(f"   来源: {result.get('source')}")
                        print(f"   检索类型: {result.get('retrieval_type')}")
                        print(f"   相似度: {result.get('score', 0):.4f}")
                        print(f"   内容: {result.get('text', '')[:150]}...")
                
                # 测试带上下文的检索
                context_results = hybrid_retriever.retrieve_with_context(query, top_k=5)
                print(f"\n5. 📚 测试带上下文的检索")
                print(f"   带上下文的检索结果数: {len(context_results)}")
                logger.info(f"带上下文的检索 '{query}' 找到 {len(context_results)} 个结果")
                
                if context_results:
                    for i, result in enumerate(context_results[:2]):
                        print(f"   \n   结果 {i+1}:")
                        print(f"   来源: {result.get('source')}")
                        print(f"   父级上下文数: {len(result.get('parent_chunks', []))}")
                        print(f"   内容长度: {len(result.get('full_context', ''))} 字符")
                        print(f"   检索分数: {result.get('retrieval_score', 0):.4f}")
            except Exception as e:
                print(f"   ❌ 混合检索测试失败: {e}")
                logger.error(f"混合检索测试失败: {e}")
        else:
            print(f"   ⚠️  混合检索器不可用（缺少依赖）")
        
    def check_retrieval_algorithm(self, query):
        """检查检索算法的关键词处理，增强版"""
        print(f"\n{'='*60}")
        print(f"🔍 检查检索算法: '{query}'")
        print(f"{'='*60}")
        logger.info(f"开始检查检索算法: '{query}'")
        
        # 1. 检查SQLite搜索的实现
        print("\n1. 🔍 检查SQLite搜索实现")
        # 直接使用SQLiteIndex的search_chunks方法
        all_chunks = self.sqlite_index.search_chunks("", limit=1000)
        
        # 模拟SQLite的LIKE搜索
        query_lower = query.lower()
        matches = []
        for chunk in all_chunks:
            text = chunk.get('text', '').lower()
            title = chunk.get('title', '').lower()
            if query_lower in text or query_lower in title:
                matches.append(chunk)
        
        print(f"   模拟LIKE搜索结果数: {len(matches)}")
        logger.info(f"模拟LIKE搜索 '{query}' 找到 {len(matches)} 个结果")
        
        if matches:
            for i, match in enumerate(matches[:3]):
                print(f"   \n   匹配 {i+1}:")
                print(f"   来源: {match.get('source')}")
                print(f"   内容: {match.get('text', '')[:150]}...")
        
        return matches
    
    def check_track_to_flow(self):
        """专门检查Track-to-Flow相关内容，增强版"""
        print(f"\n{'='*60}")
        print("🔍 专门检查Track-to-Flow相关内容")
        print(f"{'='*60}")
        logger.info("开始检查Track-to-Flow相关内容")
        
        # 1. 检查所有块中是否包含"Track-to-Flow"或相关关键词
        all_chunks = self.sqlite_index.search_chunks("", limit=1000)
        
        track_to_flow_matches = []
        t2f_matches = []
        flow_matches = []
        track_matches = []
        
        for chunk in all_chunks:
            text = chunk.get('text', '').lower()
            if 'track-to-flow' in text:
                track_to_flow_matches.append(chunk)
            if 't2f' in text:
                t2f_matches.append(chunk)
            if 'flow' in text:
                flow_matches.append(chunk)
            if 'track' in text:
                track_matches.append(chunk)
        
        print(f"\n1. 📊 Track-to-Flow相关统计")
        print(f"   包含 'track-to-flow' 的块数: {len(track_to_flow_matches)}")
        print(f"   包含 't2f' 的块数: {len(t2f_matches)}")
        print(f"   包含 'flow' 的块数: {len(flow_matches)}")
        print(f"   包含 'track' 的块数: {len(track_matches)}")
        
        logger.info(f"Track-to-Flow相关统计: track-to-flow={len(track_to_flow_matches)}, t2f={len(t2f_matches)}, flow={len(flow_matches)}, track={len(track_matches)}")
        
        # 2. 检查包含track-to-flow的块
        if track_to_flow_matches:
            print(f"\n2. 🔍 包含'track-to-flow'的块示例")
            for i, match in enumerate(track_to_flow_matches[:3]):
                print(f"   \n   块 {i+1}:")
                print(f"   来源: {match.get('source')}")
                print(f"   内容: {match.get('text', '')[:200]}...")
        
        # 3. 检查包含t2f的块
        if t2f_matches:
            print(f"\n3. 🔍 包含't2f'的块示例")
            for i, match in enumerate(t2f_matches[:3]):
                print(f"   \n   块 {i+1}:")
                print(f"   来源: {match.get('source')}")
                print(f"   内容: {match.get('text', '')[:200]}...")
    
    def test_chunking(self, sample_text):
        """测试chunking功能"""
        if not MarkdownChunking:
            print("\n⚠️  MarkdownChunking不可用，跳过chunking测试")
            logger.warning("MarkdownChunking不可用，跳过chunking测试")
            return
        
        print(f"\n{'='*60}")
        print("📝 测试Chunking功能")
        print(f"{'='*60}")
        logger.info("开始测试chunking功能")
        
        try:
            chunker = MarkdownChunking(self.config)
            chunks = chunker.chunk(sample_text)
            print(f"   生成的块数: {len(chunks)}")
            logger.info(f"Chunking生成了 {len(chunks)} 个块")
            
            if chunks:
                for i, chunk in enumerate(chunks[:3]):
                    print(f"   \n   块 {i+1}:")
                    print(f"   块ID: {chunk.get('id')}")
                    print(f"   级别: {chunk.get('level')}")
                    print(f"   章节类型: {chunk.get('academic_section')}")
                    print(f"   包含数学公式: {chunk.get('contains_math')}")
                    print(f"   内容: {chunk.get('text', '')[:150]}...")
        except Exception as e:
            print(f"   ❌ Chunking测试失败: {e}")
            logger.error(f"Chunking测试失败: {e}")
    
    def check_config(self):
        """检查系统配置"""
        print(f"\n{'='*60}")
        print("⚙️  检查系统配置")
        print(f"{'='*60}")
        logger.info("开始检查系统配置")
        
        print("\n1. 📋 配置信息摘要")
        print(f"   配置文件路径: {self.config.config_path}")
        print(f"   配置项数量: {len(self.config.config)}")
        
        # 打印主要配置项
        print("\n2. 🔑 主要配置项")
        config_keys = list(self.config.config.keys())
        print(f"   配置项: {config_keys}")
        
        # 检查数据管道配置
        if 'data_pipeline' in self.config.config:
            print("\n3. 📊 数据管道配置")
            data_pipeline_config = self.config.config['data_pipeline']
            print(f"   数据管道配置: {data_pipeline_config}")
        
        # 检查检索配置
        if 'retrieval' in self.config.config:
            print("\n4. 🔍 检索配置")
            retrieval_config = self.config.config['retrieval']
            print(f"   检索配置: {retrieval_config}")
    
    def export_debug_info(self, output_file="debug_info.json"):
        """导出调试信息到文件"""
        print(f"\n{'='*60}")
        print(f"💾 导出调试信息")
        print(f"{'='*60}")
        
        debug_info = {
            "timestamp": self.config.get_current_timestamp(),
            "system_status": {
                "vector_store_available": self.vector_store is not None,
                "term_mapping_available": self.term_mapper is not None,
                "hybrid_retriever_available": HybridRetriever is not None
            },
            "sqlite_index": {
                "total_chunks": len(self.sqlite_index.search_chunks("", limit=1000))
            },
            "config_summary": {
                "config_keys": list(self.config.config.keys())
            }
        }
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(debug_info, f, ensure_ascii=False, indent=2)
        
        print(f"   调试信息已导出到: {output_file}")
        logger.info(f"调试信息已导出到: {output_file}")

def main():
    """主函数，增强版"""
    print("🌊 深海RAG系统 - 增强版检索调试")
    logger.info("启动增强版检索调试工具")
    
    # 加载配置
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    config = Config(config_path)
    
    # 创建调试器
    debugger = EnhancedRetrievalDebugger(config)
    
    # 1. 检查配置
    debugger.check_config()
    
    # 2. 检查SQLite索引
    if debugger.check_sqlite_index():
        # 3. 测试常见问题
        print(f"\n{'='*70}")
        print(f"🧪 测试常见查询")
        print(f"{'='*70}")
        
        test_queries = [
            "Track-to-Flow",
            "T2F",
            "稀疏流场重建",
            "流场重建",
            "flow",
            "physics",
            "reconstruction",
            "model"
        ]
        
        for query in test_queries:
            debugger.test_retrieval(query)
            debugger.check_retrieval_algorithm(query)
        
        # 4. 专门检查Track-to-Flow
        debugger.check_track_to_flow()
        
        # 5. 测试chunking功能（如果可用）
        sample_text = "# 测试章节\n\n这是一段包含数学公式的测试文本：$E=mc^2$。\n\n## 子章节\n\n这是子章节内容，包含一些技术术语。" 
        debugger.test_chunking(sample_text)
        
        # 6. 导出调试信息
        debugger.export_debug_info()
    
    print(f"\n{'='*70}")
    print(f"📊 检索调试完成")
    print(f"{'='*70}")
    logger.info("检索调试完成")

if __name__ == "__main__":
    main()
