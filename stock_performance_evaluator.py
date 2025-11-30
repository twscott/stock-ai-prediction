#!/usr/bin/env python3
"""
股票預測系統效果評估器
用於評估AI預測系統的實際投資效果
"""

import pandas as pd
import numpy as np
import pymysql
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
from sqlalchemy import create_engine
import warnings
warnings.filterwarnings('ignore')

class StockPerformanceEvaluator:
    def __init__(self):
        """初始化評估器"""
        # MySQL 連接設定 (和原系統相同)
        self.db_settings = {
            "host": "127.0.0.1",
            "port": 3306,
            "user": "root",
            "password": "",
            "db": "sst",
            "charset": "utf8"
        }
        
        try:
            self.engine = create_engine(f"mysql+pymysql://{self.db_settings['user']}:{self.db_settings['password']}@{self.db_settings['host']}/{self.db_settings['db']}")
            print("✅ 數據庫連接成功")
        except Exception as e:
            print(f"❌ 數據庫連接失敗: {e}")
            self.engine = None
    
    def get_predictions_data(self, days_back=30):
        """
        獲取過去N天的預測數據和實際表現
        """
        if not self.engine:
            print("❌ 無法連接到數據庫")
            return None
            
        sql = f"""
        SELECT 
            p.StockID as stockid,
            p.stockDate,
            p.dataType,
            p.forestPredict,
            p.xgboostPredict,
            (p.forestPredict * COALESCE(p.fscore, 1) + p.xgboostPredict * COALESCE(p.xgscore, 1)) AS finalScore,
            -- 實際表現 (預測日後1天的漲跌)
            COALESCE(
                (SELECT ((t2.StockPrice - t1.StockPrice) / t1.StockPrice * 100)
                 FROM tradeData t1 
                 INNER JOIN tradeData t2 ON t1.stockid = t2.stockid 
                 WHERE t1.stockid = p.StockID 
                   AND t1.TransDate = p.stockDate 
                   AND t2.TransDate = DATE_ADD(t1.TransDate, INTERVAL 1 DAY)
                 LIMIT 1), 0
            ) AS actual_return_1d,
            -- 實際表現 (預測日後3天的最高漲幅)
            COALESCE(
                (SELECT MAX((t2.HPrice - t1.StockPrice) / t1.StockPrice * 100)
                 FROM tradeData t1 
                 INNER JOIN tradeData t2 ON t1.stockid = t2.stockid 
                 WHERE t1.stockid = p.StockID 
                   AND t1.TransDate = p.stockDate 
                   AND t2.TransDate BETWEEN DATE_ADD(t1.TransDate, INTERVAL 1 DAY) 
                                        AND DATE_ADD(t1.TransDate, INTERVAL 3 DAY)
                ), 0
            ) AS actual_return_3d_max
        FROM ai_predict p
        WHERE p.stockDate >= DATE_SUB(CURRENT_DATE, INTERVAL {days_back} DAY)
          AND (p.forestPredict >= 0.7 OR p.xgboostPredict >= 0.7 OR (p.forestPredict * COALESCE(p.fscore, 1) + p.xgboostPredict * COALESCE(p.xgscore, 1)) >= 1.0)
        ORDER BY p.stockDate DESC, finalScore DESC
        """
        
        try:
            df = pd.read_sql(sql, self.engine)
            print(f"✅ 成功獲取 {len(df)} 筆預測數據")
            return df
        except Exception as e:
            print(f"❌ 獲取數據失敗: {e}")
            return None
    
    def calculate_investment_performance(self, df, investment_amount=100000):
        """
        計算投資績效
        """
        if df is None or len(df) == 0:
            return None
            
        # 模擬投資策略
        results = []
        
        # 按日期分組，每天選取評分最高的前5只股票
        daily_picks = df.groupby('stockDate').apply(
            lambda x: x.nlargest(5, 'finalScore')
        ).reset_index(drop=True)
        
        total_invested = 0
        total_return = 0
        win_count = 0
        total_trades = 0
        
        for _, row in daily_picks.iterrows():
            # 每只股票投資固定金額
            single_investment = investment_amount / 5
            
            # 計算報酬率 (使用3天最高點)
            return_rate = row['actual_return_3d_max'] / 100  # 轉換為小數
            
            # 計算收益 (假設能在3天內的最高點賣出)
            if return_rate >= 0.06:  # 達到6%目標
                profit = single_investment * min(return_rate, 0.10)  # 最高賺10%
                win_count += 1
            elif return_rate >= 0.03:  # 3-6%之間部分獲利
                profit = single_investment * return_rate * 0.7  # 獲利70%
            else:  # 未達目標，小虧或持平
                profit = single_investment * max(return_rate * 0.5, -0.02)  # 最多虧2%
            
            total_return += profit
            total_invested += single_investment
            total_trades += 1
            
            results.append({
                'date': row['stockDate'],
                'stockid': row['stockid'],
                'predicted_score': row['finalScore'],
                'actual_return': return_rate,
                'profit': profit,
                'cumulative_return': total_return
            })
        
        # 計算總體績效
        performance = {
            'total_invested': total_invested,
            'total_return': total_return,
            'net_profit': total_return,
            'roi_percentage': (total_return / total_invested * 100) if total_invested > 0 else 0,
            'win_rate': (win_count / total_trades * 100) if total_trades > 0 else 0,
            'total_trades': total_trades,
            'avg_return_per_trade': total_return / total_trades if total_trades > 0 else 0,
            'details': results
        }
        
        return performance
    
    def analyze_prediction_accuracy(self, df):
        """
        分析預測準確性
        """
        if df is None or len(df) == 0:
            return None
            
        # 定義成功標準
        df['success_6pct'] = df['actual_return_1d'] >= 6
        df['success_3pct'] = df['actual_return_1d'] >= 3
        df['success_max_6pct'] = df['actual_return_3d_max'] >= 6
        
        # 按預測評分分組分析
        df['score_range'] = pd.cut(df['finalScore'], 
                                  bins=[0, 0.8, 1.2, 1.6, float('inf')], 
                                  labels=['低(0-0.8)', '中(0.8-1.2)', '高(1.2-1.6)', '極高(1.6+)'])
        
        accuracy_analysis = {}
        
        # 整體準確性
        accuracy_analysis['overall'] = {
            '6%_1day_accuracy': df['success_6pct'].mean() * 100,
            '3%_1day_accuracy': df['success_3pct'].mean() * 100,
            '6%_3day_max_accuracy': df['success_max_6pct'].mean() * 100,
            'avg_actual_return_1d': df['actual_return_1d'].mean(),
            'avg_actual_return_3d_max': df['actual_return_3d_max'].mean()
        }
        
        # 按評分範圍分析
        accuracy_analysis['by_score'] = df.groupby('score_range').agg({
            'success_6pct': 'mean',
            'success_3pct': 'mean', 
            'success_max_6pct': 'mean',
            'actual_return_1d': 'mean',
            'actual_return_3d_max': 'mean',
            'stockid': 'count'
        }).round(3)
        
        # 按策略類型分析
        accuracy_analysis['by_strategy'] = df.groupby('dataType').agg({
            'success_6pct': 'mean',
            'success_max_6pct': 'mean',
            'actual_return_3d_max': 'mean',
            'stockid': 'count'
        }).round(3)
        
        return accuracy_analysis
    
    def generate_report(self, days_back=30):
        """
        生成完整的績效評估報告
        """
        print(f"📊 開始分析過去 {days_back} 天的預測效果...")
        print("=" * 60)
        
        # 獲取數據
        df = self.get_predictions_data(days_back)
        if df is None:
            print("❌ 無法獲取數據，請檢查數據庫連接")
            return
        
        # 計算投資績效
        performance = self.calculate_investment_performance(df)
        if performance:
            print("💰 投資績效分析:")
            print(f"   總交易次數: {performance['total_trades']}")
            print(f"   總投資金額: {performance['total_invested']:,.0f} 元")
            print(f"   總收益: {performance['net_profit']:,.0f} 元")
            print(f"   投資報酬率: {performance['roi_percentage']:.2f}%")
            print(f"   勝率: {performance['win_rate']:.1f}%")
            print(f"   每筆交易平均收益: {performance['avg_return_per_trade']:,.0f} 元")
            print()
        
        # 分析預測準確性
        accuracy = self.analyze_prediction_accuracy(df)
        if accuracy:
            print("🎯 預測準確性分析:")
            overall = accuracy['overall']
            print(f"   1日達6%目標準確率: {overall['6%_1day_accuracy']:.1f}%")
            print(f"   1日達3%目標準確率: {overall['3%_1day_accuracy']:.1f}%") 
            print(f"   3日最高達6%目標準確率: {overall['6%_3day_max_accuracy']:.1f}%")
            print(f"   平均1日實際報酬: {overall['avg_actual_return_1d']:.2f}%")
            print(f"   平均3日最高報酬: {overall['avg_actual_return_3d_max']:.2f}%")
            print()
            
            print("📈 按預測評分分析:")
            print(accuracy['by_score'][['success_6pct', 'success_max_6pct', 'actual_return_3d_max', 'stockid']])
            print()
            
            print("🎪 按策略類型分析:")
            print(accuracy['by_strategy'])
        
        return df, performance, accuracy
    
    def suggest_improvements(self, performance, accuracy):
        """
        根據分析結果提出改善建議
        """
        print("\n🔧 改善建議:")
        print("=" * 40)
        
        if performance and accuracy:
            roi = performance['roi_percentage']
            win_rate = performance['win_rate']
            accuracy_6pct = accuracy['overall']['6%_1day_accuracy']
            
            # 基於結果提出針對性建議
            if roi < 5:
                print("📉 投資報酬率偏低，建議:")
                print("   • 提高預測模型的門檻值")
                print("   • 增加更多技術指標和基本面數據")
                print("   • 考慮加入止損機制")
            
            if win_rate < 60:
                print("🎲 勝率偏低，建議:")
                print("   • 重新檢視特徵工程")
                print("   • 考慮使用時間序列交叉驗證")
                print("   • 加入市場情緒指標")
            
            if accuracy_6pct < 30:
                print("🎯 預測準確性有待改善，建議:")
                print("   • 檢查是否存在數據洩漏")
                print("   • 增加樣本數量")
                print("   • 考慮ensemble不同時間週期的模型")
        
        # 通用改善建議
        print("\n📋 系統性改善建議:")
        print("   1. 實施嚴格的時間序列驗證")
        print("   2. 加入風險管理機制 (停損、資金管理)")
        print("   3. 建立模型性能監控和自動重訓練")
        print("   4. 考慮投資組合優化和相關性分析")
        print("   5. 增加回測深度和不同市場環境測試")

def main():
    """主函數"""
    print("🤖 股票AI預測系統效果評估器")
    print("=" * 50)
    
    evaluator = StockPerformanceEvaluator()
    
    # 執行評估
    try:
        df, performance, accuracy = evaluator.generate_report(days_back=14)  # 分析最近2週
        evaluator.suggest_improvements(performance, accuracy)
    except Exception as e:
        print(f"❌ 評估過程發生錯誤: {e}")
        print("\n🔧 基本改善建議 (不依賴實際數據):")
        print("=" * 40)
        print("1. 確保數據庫連接正常")
        print("2. 檢查預測數據表是否存在且有數據")
        print("3. 建立回測框架進行歷史驗證")
        print("4. 實施風險控制機制")
        print("5. 加入模型監控和效果追蹤")

if __name__ == "__main__":
    main()