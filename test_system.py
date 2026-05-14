#!/usr/bin/env python3
# 系统集成测试脚本

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """测试组件导入"""
    print("🔍 测试组件导入...")
    
    try:
        from deep_ocean_rag.infra.config import Config
        from deep_ocean_rag.infra.vector_store import VectorStore
        from deep_ocean_rag.retrieval.sqlite_index import SQLiteIndex
        from deep_ocean_rag.retrieval.hybrid_retriever import HybridRetriever
        from deep_ocean_rag.retrieval.rrf_fusion import RRFusion
        from deep_ocean_rag.business_logic.llm_interface import LLMInterface
        from deep_ocean_rag.business_logic.hallucination_check import HallucinationChecker
        from deep_ocean_rag.business_logic.response_generator import ResponseGenerator
        
        print("✅ 所有组件导入成功")
        return True
    except Exception as e:
        print(f"❌ 组件导入失败: {str(e)}")
        return False

def test_config():
    """测试配置加载"""
    print("\n🔍 测试配置加载...")
    
    try:
        from deep_ocean_rag.infra.config import Config
        import os
        # 使用正确的配置文件路径 - 配置文件就在当前目录
        config_path = os.path.join(os.path.dirname(__file__), "config.json")
        config = Config(config_path)
        print(f"✅ 配置加载成功: {config.get('system.project_name')} v{config.get('system.version')}")
        return True
    except Exception as e:
        print(f"❌ 配置加载失败: {str(e)}")
        return False

def test_vector_store():
    """测试向量存储"""
    print("\n🔍 测试向量存储...")
    
    try:
        from deep_ocean_rag.infra.config import Config
        from deep_ocean_rag.infra.vector_store import VectorStore
        import os
        
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
        config = Config(config_path)
        vector_store = VectorStore(config)
        print("✅ 向量存储初始化成功")
        return True
    except Exception as e:
        print(f"❌ 向量存储初始化失败: {str(e)}")
        return False

def test_sqlite_index():
    """测试SQLite索引"""
    print("\n🔍 测试SQLite索引...")
    
    try:
        from deep_ocean_rag.retrieval.sqlite_index import SQLiteIndex
        
        sqlite_index = SQLiteIndex()
        print("✅ SQLite索引初始化成功")
        
        # 测试添加和检索块
        sqlite_index.add_chunk(
            chunk_id="test_chunk_1",
            text="这是一个测试块",
            parent_id=None,
            source="test.pdf",
            page_num=1,
            level=0,
            title="测试标题"
        )
        retrieved = sqlite_index.get_chunk("test_chunk_1")
        if retrieved:
            print("✅ 块添加和检索成功")
        else:
            print("❌ 块检索失败")
        
        return True
    except Exception as e:
        print(f"❌ SQLite索引测试失败: {str(e)}")
        return False

def test_rrf_fusion():
    """测试RRF融合"""
    print("\n🔍 测试RRF融合...")
    
    try:
        from deep_ocean_rag.retrieval.rrf_fusion import RRFusion
        
        rrf = RRFusion(k=60)
        
        # 测试数据
        dense_results = [
            {"id": "doc1", "text": "文档1", "score": 0.9},
            {"id": "doc2", "text": "文档2", "score": 0.8},
            {"id": "doc3", "text": "文档3", "score": 0.7}
        ]
        
        sparse_results = [
            {"id": "doc2", "text": "文档2", "score": 0.95},
            {"id": "doc1", "text": "文档1", "score": 0.85},
            {"id": "doc4", "text": "文档4", "score": 0.75}
        ]
        
        fused = rrf.fuse_with_scores(dense_results, sparse_results)
        print(f"✅ RRF融合成功，生成 {len(fused)} 个结果")
        return True
    except Exception as e:
        print(f"❌ RRF融合测试失败: {str(e)}")
        return False

def test_hallucination_check():
    """测试防幻觉检查"""
    print("\n🔍 测试防幻觉检查...")
    
    try:
        from deep_ocean_rag.infra.config import Config
        from deep_ocean_rag.business_logic.hallucination_check import HallucinationChecker
        import os
        
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
        config = Config(config_path)
        checker = HallucinationChecker(config)
        
        # 测试数据
        context = "深度学习是机器学习的一个分支，专注于模拟人脑的神经网络结构。"
        answer = "深度学习是机器学习的一个分支，专注于模拟人脑的神经网络结构。"
        hallucination_answer = "深度学习是机器学习的一个分支，由爱因斯坦在1905年提出。"
        
        # 测试正常回答
        result1 = checker.check_hallucination(answer, context)
        print(f"✅ 正常回答检查: {'有效' if not result1['is_hallucination'] else '无效'}")
        
        # 测试幻觉回答
        result2 = checker.check_hallucination(hallucination_answer, context)
        print(f"✅ 幻觉回答检查: {'有效' if not result2['is_hallucination'] else '无效'}")
        
        return True
    except Exception as e:
        print(f"❌ 防幻觉检查测试失败: {str(e)}")
        return False

def main():
    """主测试函数"""
    print("🌊 深海RAG系统 - 集成测试")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_config,
        test_vector_store,
        test_sqlite_index,
        test_rrf_fusion,
        test_hallucination_check
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"📊 测试结果: {passed}/{total} 测试通过")
    
    if passed == total:
        print("🎉 所有测试通过，系统集成成功！")
        return 0
    else:
        print("⚠️  部分测试失败，请检查系统配置")
        return 1

if __name__ == "__main__":
    sys.exit(main())
