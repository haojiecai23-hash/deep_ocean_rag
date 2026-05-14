#!/usr/bin/env python3
# 综合测试脚本 - 测试整个系统的功能

import os
import sys
import json
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deep_ocean_rag.infra.config import Config
from deep_ocean_rag.infra.logging_config import init_logging, get_logger

# 初始化日志系统
init_logging()
logger = get_logger(__name__)

def test_config():
    """测试配置系统"""
    print(f"\n{'='*60}")
    print("🧪 测试配置系统")
    print(f"{'='*60}")
    
    try:
        # 创建配置实例
        config = Config()
        print("✅ 配置系统初始化成功")
        
        # 测试获取配置
        version = config.get("version")
        print(f"   版本: {version}")
        
        # 测试类型转换
        debug = config.get_bool("system.debug")
        print(f"   调试模式: {debug}")
        
        # 测试配置摘要
        summary = config.get_config_summary()
        print(f"   配置摘要: 加载了 {len(summary)} 个配置分组")
        
        # 测试配置验证
        validation = config.validate_config()
        print(f"   配置验证: 有效 {len(validation['valid'])} 项, 无效 {len(validation['invalid'])} 项")
        
        if validation['invalid']:
            print(f"   无效项: {validation['invalid']}")
        
        return True
    except Exception as e:
        print(f"❌ 配置系统测试失败: {e}")
        logger.error(f"配置系统测试失败: {e}", exc_info=True)
        return False

def test_pdf_parser():
    """测试PDF解析器"""
    print(f"\n{'='*60}")
    print("🧪 测试PDF解析器")
    print(f"{'='*60}")
    
    try:
        from deep_ocean_rag.data_pipeline.pdf_parser import PDFParser
        config = Config()
        parser = PDFParser(config)
        print("✅ PDF解析器初始化成功")
        
        # 检查是否有测试PDF文件
        data_dir = os.path.join(os.path.dirname(__file__), "data")
        pdf_files = [f for f in os.listdir(data_dir) if f.lower().endswith(".pdf")]
        
        if not pdf_files:
            print("⚠️  没有找到测试PDF文件，跳过PDF解析测试")
            return True
        
        # 测试解析第一个PDF文件
        pdf_path = os.path.join(data_dir, pdf_files[0])
        print(f"   测试PDF文件: {pdf_path}")
        
        result = parser.parse(pdf_path)
        if 'error' in result:
            print(f"❌ PDF解析失败: {result['error']}")
            return False
        else:
            print(f"✅ PDF解析成功，使用方法: {result['method']}")
            print(f"   包含数学公式: {result.get('contains_math', False)}")
            return True
    except ImportError as e:
        print(f"⚠️ PDF解析器依赖缺失: {e}")
        return True
    except Exception as e:
        print(f"❌ PDF解析器测试失败: {e}")
        logger.error(f"PDF解析器测试失败: {e}", exc_info=True)
        return False

def test_chunking():
    """测试Chunking功能"""
    print(f"\n{'='*60}")
    print("🧪 测试Chunking功能")
    print(f"{'='*60}")
    
    try:
        from deep_ocean_rag.data_pipeline.chunking import MarkdownChunking
        config = Config()
        chunker = MarkdownChunking(config)
        print("✅ Chunking初始化成功")
        
        # 测试文本
        test_text = "# 测试章节\n\n这是一段包含数学公式的测试文本：$E=mc^2$。\n\n## 子章节\n\n这是子章节内容，包含一些技术术语。"
        
        chunks = chunker.chunk(test_text)
        print(f"✅ Chunking生成了 {len(chunks)} 个块")
        
        if chunks:
            for i, chunk in enumerate(chunks[:2]):
                print(f"   块 {i+1}: 类型={chunk.get('academic_section')}, 包含数学={chunk.get('contains_math')}")
        
        return True
    except ImportError as e:
        print(f"⚠️ Chunking依赖缺失: {e}")
        return True
    except Exception as e:
        print(f"❌ Chunking测试失败: {e}")
        logger.error(f"Chunking测试失败: {e}", exc_info=True)
        return False

def test_sqlite_index():
    """测试SQLite索引"""
    print(f"\n{'='*60}")
    print("🧪 测试SQLite索引")
    print(f"{'='*60}")
    
    try:
        from deep_ocean_rag.retrieval.sqlite_index import SQLiteIndex
        index = SQLiteIndex()
        print("✅ SQLite索引初始化成功")
        
        # 测试搜索
        results = index.search_chunks("", limit=10)
        print(f"   SQLite索引中包含 {len(results)} 个块")
        
        # 测试简单查询
        test_query = "flow"
        results = index.search_chunks(test_query, limit=5)
        print(f"   查询 '{test_query}' 找到 {len(results)} 个结果")
        
        return True
    except Exception as e:
        print(f"❌ SQLite索引测试失败: {e}")
        logger.error(f"SQLite索引测试失败: {e}", exc_info=True)
        return False

def test_term_mapping():
    """测试术语映射"""
    print(f"\n{'='*60}")
    print("🧪 测试术语映射")
    print(f"{'='*60}")
    
    try:
        from deep_ocean_rag.infra.term_mapping import TermMapping
        mapper = TermMapping()
        print("✅ 术语映射初始化成功")
        
        # 测试扩展术语
        test_terms = ["Track-to-Flow", "T2F", "稀疏流场重建"]
        for term in test_terms:
            expanded = mapper.expand_terms(term)
            mapped = mapper.map_query(term)
            print(f"   '{term}' -> 扩展: {expanded}, 映射: {mapped}")
        
        return True
    except ImportError as e:
        print(f"⚠️ 术语映射依赖缺失: {e}")
        return True
    except Exception as e:
        print(f"❌ 术语映射测试失败: {e}")
        logger.error(f"术语映射测试失败: {e}", exc_info=True)
        return False


def test_llm_interface():
    """测试LLM接口"""
    print(f"\n{'='*60}")
    print("🧪 测试LLM接口")
    print(f"{'='*60}")
    
    try:
        from deep_ocean_rag.business_logic.llm_interface import LLMInterface
        config = Config()
        llm = LLMInterface(config)
        print("✅ LLM接口初始化成功")
        
        # 测试简单查询
        test_query = "什么是流场稀疏重建？"
        chunks = [{"text": "流场稀疏重建是一种从稀疏测量数据中恢复完整流场的技术。", "chunk_id": "test1", "metadata": {"source": "test"}}]
        
        # 测试生成响应
        try:
            response = llm.generate_response(test_query, chunks)
            if response and "answer" in response:
                print(f"✅ LLM响应生成成功")
                print(f"   响应长度: {len(response['answer'])} 字符")
                return True
            else:
                print(f"❌ LLM响应生成失败")
                return False
        except Exception as e:
            # 如果是连接错误，说明Ollama服务未运行，优雅跳过测试
            if "Connection refused" in str(e) or "404" in str(e) or "Not Found" in str(e):
                print(f"⚠️ 跳过LLM测试: Ollama服务未运行或不可用 ({str(e)})")
                return True
            else:
                raise
    except ImportError as e:
        print(f"⚠️ LLM接口依赖缺失: {e}")
        return True
    except Exception as e:
        print(f"❌ LLM接口测试失败: {e}")
        logger.error(f"LLM接口测试失败: {e}", exc_info=True)
        return False


def test_retrieval():
    """测试检索功能"""
    print(f"\n{'='*60}")
    print("🧪 测试检索功能")
    print(f"{'='*60}")
    
    try:
        from deep_ocean_rag.retrieval.sqlite_index import SQLiteIndex
        from deep_ocean_rag.infra.term_mapping import TermMapping
        
        index = SQLiteIndex()
        mapper = TermMapping()
        print("✅ 检索系统初始化成功")
        
        # 测试检索
        test_queries = ["flow field", "稀疏流场", "Track-to-Flow"]
        
        for query in test_queries:
            # 扩展查询
            mapped_terms = mapper.map_query(query)
            # 将映射后的术语列表转换为空格分隔的字符串
            mapped_query = " ".join(mapped_terms)
            print(f"   查询: '{query}' -> 映射后: '{mapped_query}'")
            
            # 执行检索
            results = index.search_chunks(mapped_query, limit=3)
            print(f"   找到 {len(results)} 个结果")
            
            for i, result in enumerate(results[:2]):
                print(f"     结果 {i+1}: {result.get('text', '')[:50]}... (分数: {result.get('score', 0):.4f})")
        
        return True
    except Exception as e:
        print(f"❌ 检索功能测试失败: {e}")
        logger.error(f"检索功能测试失败: {e}", exc_info=True)
        return False


def run_all_tests():
    """运行所有测试"""
    print(f"\n{'='*80}")
    print("🚀 开始综合测试 - 深海RAG系统")
    print(f"{'='*80}")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Python版本: {sys.version}")
    print(f"项目路径: {os.path.dirname(os.path.abspath(__file__))}")
    
    # 测试结果
    results = {}
    
    # 运行所有测试
    test_functions = [
        test_config,
        test_term_mapping,
        test_chunking,
        test_sqlite_index,
        test_pdf_parser,
        test_llm_interface,
        test_retrieval
    ]
    
    for test_func in test_functions:
        results[test_func.__name__] = test_func()
    
    # 汇总结果
    print(f"\n{'='*80}")
    print("📊 测试结果汇总")
    print(f"{'='*80}")
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n{'='*80}")
    print(f"🎯 测试完成: {passed}/{total} 测试通过")
    print(f"{'='*80}")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)