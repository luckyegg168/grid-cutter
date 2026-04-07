# GridCutter v2

自動偵測分鏡 / 角色設定圖的格線，互動編輯後批次切割。

## 安裝

```bash
pip install -r requirements.txt
python grid_cutter.py
```

## 專案結構

```
D:\cutter\
├── grid_cutter.py          # 主程式 (single-file app)
├── pyproject.toml           # ruff + pytest 設定
├── requirements.txt
├── SPEC.md
├── tests/
│   └── test_grid_cutter.py  # 23 unit tests
└── images/                  # 範例圖片
```

## 功能總覽

| 功能 | 說明 |
|------|------|
| 自動偵測格線 | 投影法偵測深色分隔線，精準識別各式格線佈局 |
| ＋ 水平線 / ＋ 垂直線 | 切換模式後點擊畫布新增格線 |
| 拖曳移動格線 | 左鍵拖曳調整位置 |
| 右鍵刪除 | 右鍵點擊格線即刪除 |
| Undo / Redo (F6) | Ctrl+Z / Ctrl+Y，50 層歷史紀錄 |
| 旋轉 90° (F7) | R 鍵或按鈕，格線自動隨之變換 |
| 匯出格式 (F8) | PNG / JPEG / WebP 選擇 |
| 面板預覽 (F9) | 切割前預覽所有面板縮圖 |
| 快捷鍵 (F10) | Ctrl+O/Z/Y/D/S/T, R, Esc |
| 深色/淺色主題 (F11) | Ctrl+T 切換 Catppuccin Mocha / Latte |
| 自動輸出資料夾 (F12) | 預設存到同層 output/ 目錄 |
| 拖放檔案 (F13) | 安裝 tkinterdnd2 後支援拖放開啟 |
| 邊距裁切 (F14) | 0–50px 內縮滑桿，去除面板黑邊 |
| 最近檔案 (F15) | 側欄顯示最近 8 筆，點擊快速開啟 |
| 批次切割 | 對整個資料夾套用相同格線設定 |
| 縮放 | 滑鼠滾輪 + 滑桿，10%–300% |
| i18n | 繁中（預設）/ 英文 |

## 快捷鍵

| 按鍵 | 功能 |
|------|------|
| Ctrl+O | 開啟圖片 |
| Ctrl+Z | 復原 |
| Ctrl+Y | 重做 |
| Ctrl+D | 自動偵測格線 |
| R | 旋轉 90° |
| Ctrl+S | 切割儲存 |
| Ctrl+T | 切換主題 |
| Esc | 回到一般模式 |

## 開發

```bash
# lint
ruff check .

# test
python -m pytest tests/ -v
```

## 偵測結果範例

- 分鏡圖 → 4 行 × 4 欄 = 16 格 ✓
- 直條漫畫 (2格) → 2 行 × 1 欄 = 2 格 ✓
- 垂直條 (4格) → 4 行 × 1 欄 = 4 格 ✓