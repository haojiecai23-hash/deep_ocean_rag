#!/usr/bin/env python3
# 数据处理脚本 - 用于处理PDF文件并加载到系统中

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deep_ocean_rag.infra.config import Config
from deep_ocean_rag.infra.logging_config import init_logging, get_logger
from deep_ocean_rag.data_pipeline.pdf_parser import PDFParser
from deep_ocean_rag.data_pipeline.chunking import MarkdownChunking
from deep_ocean_rag.retrieval.sqlite_index import SQLiteIndex
# 移除此处的VectorStore导入，将在函数内部按需导入

# 初始化日志系统
init_logging()
logger = get_logger(__name__)

def process_pdf_file(pdf_path, config):
    """处理单个PDF文件"""
    try:
        logger.info(f"🔄 开始处理文件: {pdf_path}")
        
        # 验证文件存在
        if not os.path.exists(pdf_path):
            logger.error(f"❌ 文件不存在: {pdf_path}")
            return False
        
        # 验证文件是PDF
        if not pdf_path.lower().endswith('.pdf'):
            logger.error(f"❌ 不是PDF文件: {pdf_path}")
            return False
        
        # 1. 解析PDF
        parser = PDFParser(config)
        parse_result = parser.parse(pdf_path)
        
        if 'error' in parse_result:
            logger.error(f"❌ 解析失败: {parse_result['error']}")
            return False
        
        # 2. 处理解析结果，提取文本
        if 'markdown' in parse_result:
            # 优先使用 markdown（含页码标题 "# 第 N 页"），两种解析器均支持
            text_content = parse_result['markdown']
            parse_method = parse_result.get('method', 'unknown')
            logger.info(f"✅ 使用 {parse_method} 解析成功，包含数学公式: {parse_result.get('contains_math', False)}")
        elif 'pages' in parse_result:
            # 兜底：合并页面文本（不含页码标题，仅用于极少数情况）
            text_content = '\n'.join([page['text'] for page in parse_result['pages']])
            parse_method = 'pymupdf_raw'
            logger.warning("⚠️ 使用原始页面文本（无页码信息），建议检查解析器")
        else:
            logger.error(f"❌ 解析结果格式错误: {parse_result.keys()}")
            return False
        
        logger.info(f"📄 文本内容长度: {len(text_content)} 字符")
        
        # 3. 结构化切分
        chunker = MarkdownChunking(config)
        chunks = chunker.chunk(text_content)
        
        # 4. 为每个块添加元数据
        pdf_filename = os.path.basename(pdf_path)
        for i, chunk in enumerate(chunks):
            chunk.update({
                'source': pdf_filename,
                'file_path': pdf_path,
                'parse_method': parse_method,
                # 保留 chunking 阶段提取的 page_num（可能为 None），不强制默认为 1
                'page_num': chunk.get('page_num'),
                'chunk_index': i,
                'total_chunks': len(chunks)
            })
        
        if not chunks:
            logger.error(f"❌ 切分失败: {pdf_path}")
            return False
        
        logger.info(f"✅ 生成 {len(chunks)} 个块")
        
        # 3. 尝试存储到向量库（如果依赖可用）
        try:
            from deep_ocean_rag.infra.vector_store import VectorStore
            vector_store = VectorStore(config)
            vector_store.add_chunks(chunks)
            logger.info(f"✅ 向量存储完成")
        except ImportError as e:
            logger.warning(f"⚠️  跳过向量存储（缺少依赖: {e}")
        except Exception as e:
            logger.error(f"❌ 向量存储失败: {str(e)}", exc_info=True)
        
        # 4. 存储到SQLite索引
        try:
            sqlite_index = SQLiteIndex()
            sqlite_index.add_chunks(chunks, source=pdf_filename)
            logger.info(f"✅ SQLite索引完成，添加了 {len(chunks)} 个块")
        except Exception as e:
            logger.error(f"❌ SQLite索引失败: {str(e)}", exc_info=True)
            return False
        
        logger.info(f"✅ 文件处理完成: {pdf_path}")
        return True
    except Exception as e:
        logger.error(f"❌ 处理文件时发生未知错误: {str(e)}", exc_info=True)
        return False

def main():
    """主函数"""
    try:
        logger.info("🌊 启动深海RAG系统 - PDF处理流水线")
        print("🌊 深海RAG系统 - PDF处理流水线")
        print("=" * 50)
        
        # 加载配置
        config_path = os.path.join(os.path.dirname(__file__), "config.json")
        logger.info(f"使用配置文件: {config_path}")
        config = Config(config_path)
        
        # 获取data目录
        data_dir = os.path.join(os.path.dirname(__file__), "data")
        logger.info(f"使用数据目录: {data_dir}")
        if not os.path.exists(data_dir):
            logger.info(f"创建数据目录: {data_dir}")
            os.makedirs(data_dir)
        
        # 遍历PDF文件
        pdf_files = []
        for file in os.listdir(data_dir):
            if file.lower().endswith(".pdf"):
                pdf_file_path = os.path.join(data_dir, file)
                pdf_files.append(pdf_file_path)
        
        if not pdf_files:
            logger.warning(f"⚠️ 在 {data_dir} 目录下未找到PDF文件")
            print(f"⚠️  在 {data_dir} 目录下未找到PDF文件")
            print("请将PDF文件放入该目录后重试")
            return
        
        logger.info(f"📄 找到 {len(pdf_files)} 个PDF文件")
        print(f"📄 找到 {len(pdf_files)} 个PDF文件")
        
        # 处理所有PDF文件
        success_count = 0
        failed_count = 0
        for pdf_file in pdf_files:
            if process_pdf_file(pdf_file, config):
                success_count += 1
            else:
                failed_count += 1
        
        logger.info(f"📊 处理完成: 成功 {success_count}, 失败 {failed_count}, 总计 {len(pdf_files)}")
        print("=" * 50)
        print(f"📊 处理完成: {success_count}/{len(pdf_files)} 个文件成功")
        if failed_count > 0:
            print(f"❌ 失败: {failed_count} 个文件")
        print("✅ 现在可以开始提问了！")
        print("=" * 50)
        
    except KeyboardInterrupt:
        logger.info("👋 用户中断操作")
        print("\n👋 操作已中断")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ 主程序失败: {str(e)}", exc_info=True)
        print(f"\n❌ 程序发生错误: {str(e)}")
        print("请查看日志文件了解详细信息")
        sys.exit(1)

if __name__ == "__main__":
    main()