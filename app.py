# 主应用入口
import argparse
import sys
import os
# 添加父目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deep_ocean_rag.infra.config import Config
from deep_ocean_rag.infra.logging_config import init_logging, get_logger
from deep_ocean_rag.retrieval.sqlite_index import SQLiteIndex
from deep_ocean_rag.business_logic.response_generator import ResponseGenerator
from deep_ocean_rag.ui.web_app import WebApp

# 延迟导入，避免依赖问题
VectorStore = None
HybridRetriever = None

# 初始化日志系统
init_logging()
logger = get_logger(__name__)

class DeepOceanRAG:
    """深海RAG系统主入口"""
    
    def __init__(self, config_path: str = "config.json"):
        """初始化系统
        
        Args:
            config_path: 配置文件路径
        """
        try:
            # 如果是默认配置路径，使用app.py所在目录下的config.json
            if config_path == "config.json":
                config_path = os.path.join(os.path.dirname(__file__), "config.json")
            
            logger.info("🌊 初始化深海RAG系统...")
            logger.info(f"使用配置文件: {config_path}")
            
            self.config = Config(config_path)
            
            # 初始化各个组件
            self.vector_store = None
            self.sqlite_index = SQLiteIndex()
            
            logger.info("初始化SQLite索引...")
            
            # 尝试初始化向量存储和混合检索器
            try:
                logger.info("初始化向量存储...")
                # 动态导入，避免依赖问题
                from deep_ocean_rag.infra.vector_store import VectorStore
                from deep_ocean_rag.retrieval.hybrid_retriever import HybridRetriever
                
                self.vector_store = VectorStore(self.config)
                
                logger.info("初始化混合检索器...")
                self.retriever = HybridRetriever(self.vector_store, self.sqlite_index)
                logger.info("✅ 使用混合检索器")
            except ImportError as e:
                logger.warning(f"⚠️ 向量存储依赖缺失: {e}, 将仅使用SQLite索引")
                # 创建一个简单的检索器，仅使用SQLite索引
                class SimpleRetriever:
                    def __init__(self, sqlite_index):
                        self.sqlite_index = sqlite_index

                    def retrieve_with_context(self, query, top_k=5):
                        # 仅使用SQLite索引进行检索
                        results = self.sqlite_index.search_chunks(query, limit=top_k)
                        formatted_results = []
                        for r in results:
                            formatted_results.append({
                                "text": r.get("text", ""),
                                "full_context": r.get("text", ""),
                                "id": r.get("id", ""),
                                "source": r.get("source", ""),
                                "page_num": r.get("page_num"),          # 保留页码
                                "title": r.get("title"),                # 保留标题
                                "level": r.get("level", 0),
                                "parent_id": r.get("parent_id"),
                                "relevance_score": r.get("relevance_score", 0),
                            })
                        return formatted_results
                
                self.retriever = SimpleRetriever(self.sqlite_index)
            
            logger.info("初始化响应生成器...")
            self.response_generator = ResponseGenerator(self.config)
            
            logger.info("✅ 系统初始化完成")
        except Exception as e:
            logger.error(f"❌ 系统初始化失败: {str(e)}", exc_info=True)
            raise
    
    def run_cli(self):
        """运行命令行界面"""
        logger.info("🎯 启动命令行模式")
        print("\n🎯 深海RAG系统 - 命令行模式")
        print("=====================================")
        print("输入 'exit' 或 'quit' 退出系统")
        print("=====================================\n")
        
        while True:
            try:
                query = input("📝 请输入您的问题: ").strip()
                
                if query.lower() in ["exit", "quit", "退出"]:
                    logger.info("👋 用户退出系统")
                    print("👋 感谢使用，再见！")
                    break
                
                if not query:
                    continue
                
                logger.info(f"处理查询: {query[:50]}...")
                print("🔍 正在检索相关内容...")
                
                # 执行检索
                retrieved_chunks = self.retriever.retrieve_with_context(query, top_k=5)
                logger.info(f"检索到 {len(retrieved_chunks)} 个相关片段")
                
                print("🤖 正在生成回答...")
                # 生成响应
                response = self.response_generator.generate_with_retry(query, retrieved_chunks)
                
                # 格式化并输出结果
                formatted_response = self.response_generator.format_response(response)
                print("\n💡 回答:")
                print(formatted_response)
                
                # 输出统计信息
                stats = self.response_generator.get_statistics(response)
                stats_msg = f"检索到 {stats['retrieved_chunks']} 个片段, 生成 {stats['citation_count']} 个引用, 回答 {'有效' if stats['is_valid'] else '无效'}"
                logger.info(f"📊 统计信息: {stats_msg}")
                print(f"\n📊 统计信息: {stats_msg}")
                
            except KeyboardInterrupt:
                logger.info("👋 用户中断操作")
                print("\n👋 感谢使用，再见！")
                break
            except Exception as e:
                logger.error(f"❌ 命令行处理失败: {str(e)}", exc_info=True)
                print(f"\n❌ 错误: {str(e)}")
                print("请检查系统配置或重试\n")
    
    def run_web(self, host: str = "0.0.0.0", port: int = 5000, debug: bool = False):
        """运行Web应用
        
        Args:
            host: 主机地址
            port: 端口号
            debug: 是否开启调试模式
        """
        try:
            logger.info(f"🌐 启动Web应用 - http://{host}:{port} (debug: {debug})")
            web_app = WebApp(self.config)
            web_app.run(host=host, port=port, debug=debug)
        except Exception as e:
            logger.error(f"❌ Web应用启动失败: {str(e)}", exc_info=True)
            raise
    
    def run_api(self):
        """运行API服务（预留）"""
        logger.info("🚀 启动API服务（预留功能）")
        # API服务实现预留
        print("🚀 启动API服务（预留功能）")
        pass

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="深海RAG系统 - 基于五层架构的高性能RAG系统")
    parser.add_argument("--mode", type=str, choices=["cli", "web", "api"], 
                      default="cli", help="运行模式")
    parser.add_argument("--config", type=str, default="config.json", 
                      help="配置文件路径")
    parser.add_argument("--host", type=str, default="0.0.0.0", 
                      help="Web服务主机地址")
    parser.add_argument("--port", type=int, default=5000, 
                      help="Web服务端口号")
    parser.add_argument("--debug", action="store_true", 
                      help="开启调试模式")
    
    args = parser.parse_args()
    
    try:
        logger.info(f"启动系统，模式: {args.mode}, 配置: {args.config}")
        # 初始化系统
        rag_system = DeepOceanRAG(args.config)
        
        # 根据模式运行
        if args.mode == "cli":
            rag_system.run_cli()
        elif args.mode == "web":
            rag_system.run_web(args.host, args.port, args.debug)
        elif args.mode == "api":
            rag_system.run_api()
        
    except Exception as e:
        logger.error(f"❌ 系统启动失败: {str(e)}", exc_info=True)
        print(f"❌ 系统启动失败: {str(e)}")
        print("请检查配置文件或系统依赖")
        sys.exit(1)

if __name__ == "__main__":
    main()