#!/usr/bin/env python3
"""
改善版股票預測訓練腳本
加入時間序列驗證、風險控制和效果追蹤
"""

import pandas as pd
import numpy as np
import warnings
from datetime import datetime, timedelta
from sklearn.model_selection import TimeSeriesSplit
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.feature_selection import RFECV
import matplotlib.pyplot as plt
import pickle
import os
warnings.filterwarnings('ignore')

class ImprovedStockTrainer:
    def __init__(self):
        """初始化改善版訓練器"""
        self.random_seed = 123
        self.models = {}
        self.validation_results = {}
        
    def time_series_validation(self, X, y, model, n_splits=5):
        """
        時間序列交叉驗證 - 更嚴謹的驗證方法
        """
        tscv = TimeSeriesSplit(n_splits=n_splits)
        scores = []
        feature_importance_sum = None
        
        fold_results = []
        
        for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
            print(f"  📊 進行第 {fold+1}/{n_splits} 折驗證...")
            
            X_train_fold, X_val_fold = X.iloc[train_idx], X.iloc[val_idx]
            y_train_fold, y_val_fold = y.iloc[train_idx], y.iloc[val_idx]
            
            # 訓練模型
            model.fit(X_train_fold, y_train_fold)
            
            # 預測
            y_pred_proba = model.predict_proba(X_val_fold)[:, 1]
            y_pred = (y_pred_proba >= 0.5).astype(int)
            
            # 計算指標
            from sklearn.metrics import precision_score, recall_score, f1_score
            precision = precision_score(y_val_fold, y_pred, zero_division=0)
            recall = recall_score(y_val_fold, y_pred, zero_division=0)
            f1 = f1_score(y_val_fold, y_pred, zero_division=0)
            
            # 計算投資相關指標
            investment_metrics = self.calculate_investment_metrics(y_val_fold, y_pred_proba)
            
            fold_result = {
                'fold': fold + 1,
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'profit_ratio': investment_metrics['profit_ratio'],
                'win_rate': investment_metrics['win_rate'],
                'max_drawdown': investment_metrics['max_drawdown']
            }
            
            fold_results.append(fold_result)
            scores.append(f1)
            
            # 累積特徵重要性
            if hasattr(model, 'feature_importances_'):
                if feature_importance_sum is None:
                    feature_importance_sum = model.feature_importances_
                else:
                    feature_importance_sum += model.feature_importances_
            
            print(f"     F1: {f1:.3f}, 利潤率: {investment_metrics['profit_ratio']:.2f}%, 勝率: {investment_metrics['win_rate']:.1f}%")
        
        # 計算平均結果
        avg_score = np.mean(scores)
        std_score = np.std(scores)
        
        avg_feature_importance = feature_importance_sum / n_splits if feature_importance_sum is not None else None
        
        validation_result = {
            'avg_f1': avg_score,
            'std_f1': std_score,
            'fold_results': fold_results,
            'feature_importance': avg_feature_importance
        }
        
        return validation_result
    
    def calculate_investment_metrics(self, y_true, y_pred_proba, threshold=0.7):
        """
        計算投資相關指標
        """
        # 根據閾值選股
        selected = y_pred_proba >= threshold
        
        if np.sum(selected) == 0:
            return {'profit_ratio': 0, 'win_rate': 0, 'max_drawdown': 0}
        
        # 假設每次投資報酬率 (這裡用模擬數據，實際應該從數據庫獲取)
        # 成功的股票平均漲6-8%，失敗的平均跌1-2%
        returns = []
        cumulative_returns = []
        cumulative_return = 0
        
        for i in range(len(y_true)):
            if selected[i]:
                # 模擬收益率
                if y_true.iloc[i] == 1:  # 實際成功
                    return_rate = np.random.normal(6, 2)  # 平均6%，標準差2%
                else:  # 實際失敗
                    return_rate = np.random.normal(-1.5, 1)  # 平均-1.5%，標準差1%
                
                returns.append(return_rate)
                cumulative_return += return_rate
                cumulative_returns.append(cumulative_return)
        
        if len(returns) == 0:
            return {'profit_ratio': 0, 'win_rate': 0, 'max_drawdown': 0}
        
        # 計算指標
        profit_ratio = np.mean(returns)
        win_rate = np.mean(np.array(returns) > 0) * 100
        
        # 計算最大回撤
        max_drawdown = 0
        if len(cumulative_returns) > 1:
            peak = cumulative_returns[0]
            for value in cumulative_returns[1:]:
                if value > peak:
                    peak = value
                else:
                    drawdown = (peak - value) / peak * 100 if peak > 0 else 0
                    max_drawdown = max(max_drawdown, drawdown)
        
        return {
            'profit_ratio': profit_ratio,
            'win_rate': win_rate,
            'max_drawdown': max_drawdown
        }
    
    def feature_selection_with_validation(self, X, y, model, min_features=5):
        """
        基於時間序列驗證的特徵選擇
        """
        print("🔍 執行基於時間序列驗證的特徵選擇...")
        
        # 使用RFECV進行特徵選擇，但用時間序列分割
        tscv = TimeSeriesSplit(n_splits=3)
        
        # 手動實現特徵選擇，因為RFECV不直接支持TimeSeriesSplit
        feature_scores = {}
        
        for i, feature in enumerate(X.columns):
            # 計算每個特徵的重要性
            scores = []
            for train_idx, val_idx in tscv.split(X):
                X_train_fold = X.iloc[train_idx]
                y_train_fold = y.iloc[train_idx]
                X_val_fold = X.iloc[val_idx]
                y_val_fold = y.iloc[val_idx]
                
                # 只使用單個特徵訓練
                model_single = RandomForestClassifier(n_estimators=50, random_state=self.random_seed)
                model_single.fit(X_train_fold[[feature]], y_train_fold)
                
                score = model_single.score(X_val_fold[[feature]], y_val_fold)
                scores.append(score)
            
            feature_scores[feature] = np.mean(scores)
        
        # 選擇最重要的特徵
        sorted_features = sorted(feature_scores.items(), key=lambda x: x[1], reverse=True)
        selected_features = [f[0] for f in sorted_features[:max(min_features, len(sorted_features)//2)]]
        
        print(f"   ✅ 從 {len(X.columns)} 個特徵中選出 {len(selected_features)} 個重要特徵")
        
        return selected_features, feature_scores
    
    def train_with_risk_control(self, X, y, datatype='amt', max_risk_per_trade=0.02):
        """
        加入風險控制的訓練方法
        """
        print(f"\n🎯 開始訓練 {datatype} 策略模型 (加入風險控制)...")
        print("=" * 50)
        
        # 1. 特徵選擇
        model_for_selection = RandomForestClassifier(n_estimators=100, random_state=self.random_seed)
        selected_features, feature_scores = self.feature_selection_with_validation(X, y, model_for_selection)
        X_selected = X[selected_features]
        
        # 2. 時間序列驗證
        print("📈 執行時間序列交叉驗證...")
        final_model = RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            min_samples_split=50,
            min_samples_leaf=20,
            random_state=self.random_seed
        )
        
        validation_result = self.time_series_validation(X_selected, y, final_model)
        
        # 3. 在全部數據上訓練最終模型
        print("🔧 訓練最終模型...")
        final_model.fit(X_selected, y)
        
        # 4. 計算最佳閾值 (考慮風險控制)
        y_pred_proba = final_model.predict_proba(X_selected)[:, 1]
        best_threshold = self.find_optimal_threshold_with_risk_control(
            y, y_pred_proba, max_risk_per_trade
        )
        
        # 5. 保存結果
        model_result = {
            'model': final_model,
            'selected_features': selected_features,
            'feature_scores': feature_scores,
            'validation_result': validation_result,
            'best_threshold': best_threshold,
            'max_risk_per_trade': max_risk_per_trade
        }
        
        self.models[datatype] = model_result
        self.validation_results[datatype] = validation_result
        
        # 6. 輸出結果
        self.print_training_summary(datatype, model_result)
        
        return model_result
    
    def find_optimal_threshold_with_risk_control(self, y_true, y_pred_proba, max_risk=0.02):
        """
        尋找考慮風險控制的最佳閾值
        """
        thresholds = np.arange(0.5, 0.95, 0.05)
        best_threshold = 0.5
        best_score = -float('inf')
        
        for threshold in thresholds:
            selected = y_pred_proba >= threshold
            
            if np.sum(selected) == 0:
                continue
            
            # 計算風險調整後的分數
            precision = np.mean(y_true[selected]) if np.sum(selected) > 0 else 0
            selection_rate = np.mean(selected)
            
            # 風險懲罰：如果選股太多，風險增加
            risk_penalty = max(0, selection_rate - max_risk) * 10
            
            # 綜合分數：精確度 - 風險懲罰
            score = precision - risk_penalty
            
            if score > best_score:
                best_score = score
                best_threshold = threshold
        
        return best_threshold
    
    def print_training_summary(self, datatype, model_result):
        """
        打印訓練結果摘要
        """
        validation = model_result['validation_result']
        
        print(f"\n📊 {datatype} 策略訓練結果摘要:")
        print("-" * 30)
        print(f"   平均F1分數: {validation['avg_f1']:.3f} ± {validation['std_f1']:.3f}")
        print(f"   使用特徵數: {len(model_result['selected_features'])}")
        print(f"   最佳閾值: {model_result['best_threshold']:.3f}")
        print(f"   最大單筆風險: {model_result['max_risk_per_trade']*100:.1f}%")
        
        # 顯示各折結果
        print("   各折驗證結果:")
        for fold_result in validation['fold_results']:
            print(f"     第{fold_result['fold']}折: F1={fold_result['f1']:.3f}, "
                  f"利潤率={fold_result['profit_ratio']:.1f}%, "
                  f"勝率={fold_result['win_rate']:.1f}%")
    
    def save_improved_model(self, datatype, save_path='./models'):
        """
        保存改善版模型
        """
        if datatype not in self.models:
            print(f"❌ 模型 {datatype} 尚未訓練")
            return
        
        os.makedirs(save_path, exist_ok=True)
        
        model_data = self.models[datatype]
        
        # 保存模型
        model_file = os.path.join(save_path, f'improved_{datatype}_model.pkl')
        with open(model_file, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"✅ 模型已保存至: {model_file}")
        
        # 保存特徵重要性圖表
        if model_data['validation_result']['feature_importance'] is not None:
            self.plot_feature_importance(datatype, model_data, save_path)
    
    def plot_feature_importance(self, datatype, model_data, save_path):
        """
        繪製特徵重要性圖表
        """
        features = model_data['selected_features']
        importance = model_data['validation_result']['feature_importance']
        
        if len(features) != len(importance):
            importance = model_data['model'].feature_importances_
        
        # 創建圖表
        plt.figure(figsize=(10, 6))
        indices = np.argsort(importance)[::-1]
        
        plt.bar(range(len(features)), importance[indices])
        plt.xlabel('Features')
        plt.ylabel('Importance')
        plt.title(f'{datatype} Strategy - Feature Importance')
        plt.xticks(range(len(features)), [features[i] for i in indices], rotation=45)
        plt.tight_layout()
        
        # 保存圖表
        plot_file = os.path.join(save_path, f'{datatype}_feature_importance.png')
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ 特徵重要性圖表已保存至: {plot_file}")
    
    def generate_improvement_report(self):
        """
        生成整體改善報告
        """
        print("\n📈 整體改善效果報告")
        print("=" * 50)
        
        if not self.validation_results:
            print("❌ 沒有訓練結果可供分析")
            return
        
        # 彙總所有策略的表現
        summary_data = []
        for strategy, result in self.validation_results.items():
            avg_metrics = {
                'strategy': strategy,
                'avg_f1': result['avg_f1'],
                'std_f1': result['std_f1'],
                'avg_profit_ratio': np.mean([r['profit_ratio'] for r in result['fold_results']]),
                'avg_win_rate': np.mean([r['win_rate'] for r in result['fold_results']]),
                'avg_max_drawdown': np.mean([r['max_drawdown'] for r in result['fold_results']])
            }
            summary_data.append(avg_metrics)
        
        # 創建匯總表
        summary_df = pd.DataFrame(summary_data)
        summary_df = summary_df.round(3)
        
        print("各策略表現匯總:")
        print(summary_df.to_string(index=False))
        
        # 找出最佳策略
        best_strategy = summary_df.loc[summary_df['avg_f1'].idxmax(), 'strategy']
        print(f"\n🏆 最佳策略: {best_strategy}")
        
        # 改善建議
        print("\n🔧 進一步改善建議:")
        print("1. 實施動態閾值調整機制")
        print("2. 加入宏觀經濟指標")
        print("3. 考慮使用深度學習模型")
        print("4. 建立實時監控系統")
        print("5. 實施投資組合優化")
        
        return summary_df

# 示例使用函數
def run_improved_training_demo():
    """
    運行改善版訓練示例
    """
    print("🚀 改善版股票預測訓練系統示例")
    print("=" * 50)
    print("注意: 這是示例代碼，需要連接實際數據庫")
    print()
    
    # 創建示例數據
    np.random.seed(123)
    n_samples = 1000
    
    # 生成示例特徵數據
    feature_names = ['maxPAR', 'maxAmt', 'amtDiff', 'zhuDiff', 'S0zhujin', 
                     'guai5', 'guai10', 'guai20', 'gkShadow', 'glastVolRate',
                     'ginstantMass', 'gStockDiffRate', 'bRFR', 'gMA', 'dapanrate']
    
    X = pd.DataFrame(np.random.randn(n_samples, len(feature_names)), columns=feature_names)
    
    # 生成示例目標變量 (20%的正例)
    y = pd.Series(np.random.choice([0, 1], size=n_samples, p=[0.8, 0.2]))
    
    # 初始化改善版訓練器
    trainer = ImprovedStockTrainer()
    
    # 訓練示例策略
    trainer.train_with_risk_control(X, y, 'amt_demo', max_risk_per_trade=0.03)
    
    # 保存模型
    trainer.save_improved_model('amt_demo')
    
    # 生成報告
    trainer.generate_improvement_report()

if __name__ == "__main__":
    run_improved_training_demo()