#!/usr/bin/env python3
# PDF处理调试脚本，用于分析处理失败的原因

import os
import sys
import traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deep_ocean_rag.infra.config import Config
from deep_ocean_rag.data_pipeline.pdf_parser import PDFParser
from deep_ocean_rag.data_pipeline.chunking import MarkdownChunking

class PDFDebugger:
    """PDF处理调试器"""
    
    def __init__(self, config):
        self.config = config
        self.parser = PDFParser(config)
        self.chunker = MarkdownChunking(config)
    
    def debug_pdf(self, pdf_path):
        """调试单个PDF文件的处理过程"""
        print(f"\n{'='*60}")
        print(f"📄 调试文件: {os.path.basename(pdf_path)}")
        print(f"{'='*60}")
        
        try:
            # 1. 测试PDF解析
            print("\n1. 🧪 测试PDF解析...")
            parse_result = self.parser.parse(pdf_path)
            
            if 'error' in parse_result:
                print(f"❌ 解析失败: {parse_result['error']}")
                return False
            
            # 2. 分析解析结果
            print(f"✅ 解析成功，方法: {parse_result.get('method', '未知')}")
            
            if 'markdown' in parse_result:
                content = parse_result['markdown']
                content_type = 'markdown'
            elif 'pages' in parse_result:
                content = '\n'.join([page['text'] for page in parse_result['pages']])
                content_type = f"pymupdf (共{len(parse_result['pages'])}页)"
            else:
                print(f"❌ 解析结果格式错误: {parse_result.keys()}")
                return False
            
            print(f"📄 内容类型: {content_type}")
            print(f"📏 内容长度: {len(content)} 字符")
            print(f"📄 前100字符: {content[:100]}...")
            
            # 3. 测试切分
            print("\n2. 🧪 测试切分...")
            
            # 测试Markdown解析
            if content_type == 'markdown':
                try:
                    print("🔍 测试Markdown标题解析...")
                    # 检查是否有标题
                    lines = content.split('\n')
                    title_lines = [line for line in lines if line.strip().startswith('#')]
                    print(f"📋 找到 {len(title_lines)} 个标题行")
                    if title_lines:
                        print(f"   示例标题: {title_lines[:3]}")
                except Exception as e:
                    print(f"❌ Markdown解析测试失败: {e}")
            
            # 测试实际切分
            print("\n🔪 测试实际切分...")
            try:
                chunks = self.chunker.chunk(content)
                print(f"✅ 切分成功，生成 {len(chunks)} 个块")
                if chunks:
                    for i, chunk in enumerate(chunks[:3]):
                        print(f"\n   块 {i+1}:")
                        print(f"   标题: {chunk.get('title', '无标题')}")
                        print(f"   层级: {chunk.get('level', 0)}")
                        print(f"   长度: {len(chunk.get('text', ''))} 字符")
                        print(f"   内容: {chunk.get('text', '')[:100]}...")
                return True
            except Exception as e:
                print(f"❌ 切分失败: {e}")
                print("\n🔍 切分失败详情:")
                traceback.print_exc()
                return False
            
        except Exception as e:
            print(f"❌ 调试过程中发生错误: {e}")
            print("\n🔍 错误详情:")
            traceback.print_exc()
            return False
    
    def batch_debug(self, data_dir):
        """批量调试目录中的PDF文件"""
        print(f"\n{'='*70}")
        print(f"🔍 批量调试PDF文件")
        print(f"📁 目录: {data_dir}")
        print(f"{'='*70}")
        
        # 获取所有PDF文件
        pdf_files = [os.path.join(data_dir, f) for f in os.listdir(data_dir) 
                    if f.lower().endswith('.pdf')]
        
        print(f"📄 找到 {len(pdf_files)} 个PDF文件")
        
        results = {}
        for pdf_path in pdf_files:
            success = self.debug_pdf(pdf_path)
            results[os.path.basename(pdf_path)] = success
        
        # 生成报告
        print(f"\n{'='*70}")
        print(f"📊 PDF处理调试报告")
        print(f"{'='*70}")
        
        total = len(results)
        success_count = sum(1 for s in results.values() if s)
        failure_count = total - success_count
        
        print(f"📋 总文件数: {total}")
        print(f"✅ 成功: {success_count}")
        print(f"❌ 失败: {failure_count}")
        print(f"📈 成功率: {success_count/total*100:.1f}%")
        
        if failure_count > 0:
            print("\n❌ 失败文件:")
            for file, success in results.items():
                if not success:
                    print(f"   - {file}")
        
        return results

def main():
    """主函数"""
    # 加载配置
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    config = Config(config_path)
    
    # 创建调试器
    debugger = PDFDebugger(config)
    
    # 调试data目录中的所有PDF文件
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    debugger.batch_debug(data_dir)

if __name__ == "__main__":
    main()
