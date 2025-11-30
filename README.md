# 股票AI預測系統

## 📋 系統概述

這是一個多策略股票預測AI系統，使用機器學習技術預測股票短期走勢。

### 🎯 主要功能
- 多種機器學習模型 (Random Forest, XGBoost)
- 多策略預測 (技術指標、資金流向、市場情緒等)
- 自動化訓練和預測流程
- 實時效果評估和監控

### 📊 最新測試結果 (2025-11-30)
- **投資報酬率**: 5.15% (2週)
- **勝率**: 48.0%
- **6%目標準確率**: 11.9% (1日) / 34.2% (3日最高)
- **策略數量**: 24種不同策略

## 🚀 快速開始

### 環境要求
```bash
python>=3.8
pymysql
pandas
numpy
scikit-learn
xgboost
imbalanced-learn
matplotlib
sqlalchemy
```

### 安裝依賴
```bash
pip install pymysql pandas numpy scikit-learn xgboost imbalanced-learn matplotlib sqlalchemy
```

### 運行訓練
```bash
# 執行完整訓練流程
python train_HomeTemp.bat

# 或分別執行
python forestTrain.py
python xgboostTrain.py
python ai_forestTrain.py
python ai_xgboostTrain.py
```

### 執行預測
```bash
python ai_VS_predictByModel_0.py
python ai_VS_predictByModel_1.py
```

## 📈 系統架構

### 訓練模組
- `forestTrain.py` - Random Forest模型訓練
- `xgboostTrain.py` - XGBoost模型訓練  
- `ai_forestTrain.py` - 高級Random Forest訓練
- `ai_xgboostTrain.py` - 高級XGBoost訓練
- `ai5d_forestTrain.py` - 5日策略Random Forest
- `ai5d_xgboostTrain.py` - 5日策略XGBoost

### 預測模組
- `ai_VS_predictByModel_0.py` - 基礎預測引擎
- `ai_VS_predictByModel_1.py` - 進階預測引擎
- `ai2_VS_predictByModel_0.py` - 第二層預測
- `ai5_VS_predictByModel_0.py` - 5日預測

### 評估模組
- `stock_performance_evaluator.py` - 績效評估器
- `improved_stock_trainer.py` - 改善版訓練器
- `improvement_action_plan.py` - 改善行動計劃

## 📊 策略類型

### 表現較好的策略
- **ai4d**: 54.5% 成功率
- **pavr**: 33.3% 成功率  
- **ai**: 50.0% 成功率

### 需要改善的策略
- **ivst**: 4.3% 成功率
- **xin**: 5.4% 成功率
- **gdn**: 9.4% 成功率

## 🔧 改善計劃

### 第1階段 - 立即改善 (本週)
- [x] 提高選股門檻 (0.7 → 0.8)
- [x] 加入止損機制 (3%)
- [x] 停用表現差策略
- [x] 優化資金配置

### 第2階段 - 驗證改善 (第2-3週)
- [ ] 時間序列交叉驗證
- [ ] 特徵工程優化
- [ ] 移除數據洩漏
- [ ] 建立回測框架

### 第3階段 - 系統升級 (第4週)
- [ ] 模型監控系統
- [ ] 動態權重調整
- [ ] 風險管理模組
- [ ] 投資組合優化

## ⚠️ 風險提醒

1. 股市投資有風險，過去績效不代表未來表現
2. 建議只用閒置資金，不超過總資產的10-20%
3. 需要定期監控和調整策略
4. 在不同市場環境下效果可能差異很大

## 📞 聯絡資訊

如有問題或建議，請透過GitHub Issues聯繫。

## 📄 授權

此專案僅供學習和研究使用。