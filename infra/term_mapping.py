#!/usr/bin/env python3
# 术语映射功能，支持缩写和全称的映射

class TermMapping:
    """术语映射类，用于处理术语的缩写、全称和同义词映射"""
    
    def __init__(self):
        """初始化术语映射表"""
        # 术语映射表
        self.mappings = {
            # 缩写到全称
            'T2F': ['Track-to-Flow'],
            'MPDPS': ['Multi-Physics Data Processing System'],
            'PINN': ['Physics-Informed Neural Network'],
            'RB': ['Rayleigh-Benard'],
            'DNS': ['Direct Numerical Simulation'],
            'CNN': ['Convolutional Neural Network'],
            'ML': ['Machine Learning'],
            'DL': ['Deep Learning'],
            'AI': ['Artificial Intelligence'],
            
            # 全写到缩写
            'Track-to-Flow': ['T2F'],
            'Physics-Informed Neural Network': ['PINN'],
            'Rayleigh-Benard': ['RB'],
            'Direct Numerical Simulation': ['DNS'],
            'Convolutional Neural Network': ['CNN'],
            'Machine Learning': ['ML'],
            'Deep Learning': ['DL'],
            'Artificial Intelligence': ['AI'],
            
            # 中英文映射 - 核心概念
            '稀疏流场重建': ['sparse flow field reconstruction', 'flow field reconstruction from sparse data', 'sparse reconstruction'],
            '流场重建': ['flow field reconstruction', 'field reconstruction'],
            '稀疏': ['sparse', 'sparsely', 'sparsity'],
            '重建': ['reconstruction', 'reconstruct', 'recovery'],
            '流场': ['flow field', 'fluid field', 'velocity field'],
            
            # 中英文映射 - 方法和技术
            '模型': ['model', 'models', 'approach', 'method', 'algorithm'],
            '方法': ['method', 'approach', 'technique'],
            '算法': ['algorithm', 'method'],
            '技术': ['technique', 'technology', 'method'],
            '深度学习': ['deep learning', 'DL', 'neural network'],
            '机器学习': ['machine learning', 'ML'],
            '神经网络': ['neural network', 'NN', 'network'],
            '物理信息神经网络': ['Physics-Informed Neural Network', 'PINN'],
            '卷积神经网络': ['Convolutional Neural Network', 'CNN'],
            
            # 中英文映射 - 性能和评估
            '精度': ['accuracy', 'precision', 'error'],
            '误差': ['error', 'error rate', 'loss'],
            '性能': ['performance', 'accuracy', 'result'],
            '效果': ['performance', 'result', 'effectiveness', 'accuracy'],
            '结果': ['result', 'outcome', 'output'],
            
            # 中英文映射 - 数据和实验
            '数据': ['data', 'dataset'],
            '训练': ['training', 'train', 'learning'],
            '测试': ['test', 'testing', 'evaluation'],
            '实验': ['experiment', 'experimental'],
            
            # 同义词
            'reconstruction': ['recovery', 'restoration', 'estimation', 'reconstruct'],
            'flow field': ['fluid field', 'velocity field', 'velocity distribution'],
            'sparse': ['limited', 'scarce', 'sparsely distributed'],
            'dense': ['full', 'complete', 'detailed'],
            'model': ['approach', 'method', 'algorithm', 'models'],
            'accuracy': ['precision', 'error', 'performance'],
            'training': ['learning', 'fitting', 'optimization'],
            'neural network': ['network', 'NN', 'deep learning model']
        }
        
        # 加载自定义映射（如果有）
        self._load_custom_mappings()
    
    def _load_custom_mappings(self):
        """加载自定义映射"""
        # 可以从文件加载自定义映射
        pass
    
    def expand_terms(self, query):
        """扩展查询中的术语，包含所有可能的同义词和映射
        
        Args:
            query: 原始查询
            
        Returns:
            扩展后的查询列表
        """
        expanded_terms = [query]  # 包含原始查询
        
        # 方法1: 按空格分词
        words = query.split()
        for word in words:
            if word in self.mappings:
                expanded_terms.extend(self.mappings[word])
        
        # 方法2: 检查查询中是否包含已知术语（子串匹配）
        for term in self.mappings:
            if term in query:
                expanded_terms.append(term)
                expanded_terms.extend(self.mappings[term])
        
        # 检查整个查询是否有映射
        if query in self.mappings:
            expanded_terms.extend(self.mappings[query])
        
        # 去重并返回
        return list(set(expanded_terms))
    
    def map_query(self, query):
        """映射查询，返回包含所有可能变体的查询
        
        Args:
            query: 原始查询
            
        Returns:
            映射后的查询
        """
        # 扩展查询术语
        expanded_terms = self.expand_terms(query)
        
        # 构建完整的映射查询
        mapped_queries = [query]  # 始终包含原始查询
        
        # 方法1: 按空格分词替换
        words = query.split()
        for i, word in enumerate(words):
            if word in self.mappings:
                for mapped_term in self.mappings[word]:
                    if mapped_term != word:
                        new_words = words.copy()
                        new_words[i] = mapped_term
                        new_query = ' '.join(new_words)
                        mapped_queries.append(new_query)
        
        # 方法2: 子串替换（用于中文查询）
        for term in self.mappings:
            if term in query and term != query:
                for mapped_term in self.mappings[term]:
                    if mapped_term != term:
                        new_query = query.replace(term, mapped_term)
                        mapped_queries.append(new_query)
                        # 也添加映射术语本身
                        mapped_queries.append(mapped_term)
        
        # 处理整个查询的映射
        if query in self.mappings:
            mapped_queries.extend(self.mappings[query])
        
        # 去重
        mapped_queries = list(set(mapped_queries))
        
        return mapped_queries
    
    def get_best_matches(self, query, top_n=5):
        """获取查询的最佳匹配术语
        
        Args:
            query: 原始查询
            top_n: 返回结果数量
            
        Returns:
            最佳匹配术语列表
        """
        all_mappings = self.map_query(query)
        
        # 简单的排序逻辑：优先保留原始查询，然后是较短的查询
        all_mappings.sort(key=lambda x: (x != query, len(x)))
        
        return all_mappings[:top_n]
    
    def add_mapping(self, term, mappings):
        """添加自定义映射
        
        Args:
            term: 原始术语
            mappings: 映射列表
        """
        if term in self.mappings:
            self.mappings[term].extend(mappings)
            # 去重
            self.mappings[term] = list(set(self.mappings[term]))
        else:
            self.mappings[term] = mappings
    
    def get_mappings(self, term):
        """获取术语的映射
        
        Args:
            term: 术语
            
        Returns:
            映射列表
        """
        return self.mappings.get(term, [])
    
    def has_mapping(self, term):
        """检查术语是否有映射
        
        Args:
            term: 术语
            
        Returns:
            是否有映射
        """
        return term in self.mappings
