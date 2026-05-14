# Web应用（内联引用溯源）
from flask import Flask, render_template, request, jsonify, flash, redirect, url_for
from ..infra.config import Config
from ..retrieval.sqlite_index import SQLiteIndex
from ..business_logic.response_generator import ResponseGenerator
import logging
import os

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WebApp:
    """Web应用，提供查询界面和结果展示"""
    
    def __init__(self, config: Config):
        """初始化Web应用
        
        Args:
            config: 配置实例
        """
        self.config = config
        self.app = Flask(__name__)
        self.app.secret_key = os.urandom(24)  # 用于Flash消息
        
        # 初始化组件
        self.vector_store = None
        self.sqlite_index = SQLiteIndex()
        
        # 尝试初始化向量存储，如果失败则使用SQLite索引作为备选
        try:
            from deep_ocean_rag.infra.vector_store import VectorStore
            from deep_ocean_rag.retrieval.hybrid_retriever import HybridRetriever
            self.vector_store = VectorStore(config)
            self.retriever = HybridRetriever(self.vector_store, self.sqlite_index)
            logging.info("✅ 使用混合检索器")
        except ImportError as e:
            logging.warning(f"⚠️ 向量存储依赖缺失: {e}, 将仅使用SQLite索引")
            # 创建一个简单的检索器，仅使用SQLite索引
            class SimpleRetriever:
                def __init__(self, sqlite_index):
                    self.sqlite_index = sqlite_index
                
                def retrieve_with_context(self, query, top_k=5):
                    # 仅使用SQLite索引进行检索
                    return self.sqlite_index.search_chunks(query, limit=top_k)
            
            self.retriever = SimpleRetriever(self.sqlite_index)
        
        self.response_generator = ResponseGenerator(config)
        
        # 注册路由
        self._register_routes()
    
    def _register_routes(self):
        """注册路由"""
        @self.app.route('/')
        def index():
            """主页"""
            return render_template('index.html')
        
        @self.app.route('/query', methods=['POST'])
        def query():
            """处理查询请求"""
            try:
                # 获取查询参数
                query_text = request.form.get('query', '').strip()
                if not query_text:
                    return render_template('result.html', 
                                         error="请输入查询内容",
                                         query=query_text)
                
                # 获取查询配置
                top_k = int(request.form.get('top_k', 5))
                max_context_level = int(request.form.get('max_context_level', 2))
                
                logger.info(f"处理查询: {query_text[:50]}... (top_k: {top_k}, max_context_level: {max_context_level})")
                
                # 执行检索
                retrieved_chunks = self.retriever.retrieve_with_context(query_text, top_k=top_k, max_context_level=max_context_level)
                
                logger.info(f"检索到 {len(retrieved_chunks)} 个相关片段")
                
                # 生成响应
                response = self.response_generator.generate_with_retry(query_text, retrieved_chunks)
                
                # 格式化响应
                formatted_response = self.response_generator.format_response(response)
                
                # 获取统计信息
                stats = self.response_generator.get_statistics(response)
                
                # 添加检索结果到响应中，用于显示
                for chunk in retrieved_chunks:
                    chunk['relevance_score'] = chunk.get('retrieval_score', 0.0)
                
                return render_template('result.html', 
                                     query=query_text,
                                     answer=formatted_response,
                                     response=response,
                                     stats=stats,
                                     retrieved_chunks=retrieved_chunks,
                                     top_k=top_k,
                                     max_context_level=max_context_level)
            
            except Exception as e:
                logger.error(f"查询处理失败: {str(e)}", exc_info=True)
                return render_template('result.html', 
                                     error=str(e),
                                     query=request.form.get('query', ''))
        
        @self.app.route('/api/query', methods=['POST'])
        def api_query():
            """API接口，处理查询请求"""
            try:
                data = request.get_json()
                query_text = data.get('query', '').strip()
                
                if not query_text:
                    return jsonify({'error': '请输入查询内容'}), 400
                
                # 获取查询配置
                top_k = int(data.get('top_k', 5))
                max_context_level = int(data.get('max_context_level', 2))
                
                logger.info(f"处理API查询: {query_text[:50]}... (top_k: {top_k}, max_context_level: {max_context_level})")
                
                # 执行检索
                retrieved_chunks = self.retriever.retrieve_with_context(query_text, top_k=top_k, max_context_level=max_context_level)
                
                # 生成响应
                response = self.response_generator.generate_with_retry(query_text, retrieved_chunks)
                
                return jsonify({
                    'query': query_text,
                    'response': response,
                    'stats': self.response_generator.get_statistics(response),
                    'retrieved_chunks': retrieved_chunks,
                    'top_k': top_k,
                    'max_context_level': max_context_level
                })
            
            except Exception as e:
                logger.error(f"API查询处理失败: {str(e)}", exc_info=True)
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/chunks/<chunk_id>', methods=['GET'])
        def get_chunk(chunk_id):
            """获取特定块的详细信息"""
            try:
                chunk = self.sqlite_index.get_chunk(chunk_id)
                if not chunk:
                    return jsonify({'error': '块不存在'}), 404
                
                return jsonify(chunk)
            except Exception as e:
                logger.error(f"获取块信息失败: {str(e)}", exc_info=True)
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/stats', methods=['GET'])
        def get_stats():
            """获取系统统计信息"""
            try:
                # 获取基本统计信息
                stats = {
                    'status': 'running',
                    'version': '1.0.0',
                    'features': {
                        'hybrid_retrieval': True,
                        'inline_citations': True,
                        'hallucination_prevention': True,
                        'multi_language_support': True
                    }
                }
                
                return jsonify(stats)
            except Exception as e:
                logger.error(f"获取统计信息失败: {str(e)}", exc_info=True)
                return jsonify({'error': str(e)}), 500
    
    def run(self, host='0.0.0.0', port=5000, debug=False):
        """运行Web应用
        
        Args:
            host: 主机地址
            port: 端口号
            debug: 是否开启调试模式
        """
        logger.info(f"启动Web应用，监听地址: {host}:{port}")
        self.app.run(host=host, port=port, debug=debug)
