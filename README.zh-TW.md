# 🔥 D2R Minigun Strafe（暗黑2獄火重生·亞馬遜火神砲掃射音效 Mod）

> 🌐 **語言 / Language**：[🇨🇳 简体中文](README.md) | **🇹🇼 繁體中文** | [🇺🇸 English](README.en.md)

將 **《暗黑破壞神 II：獄火重生》（Diablo II: Resurrected，相容 `3.4.29496.0`《術士君臨》DLC 及原版資料片）** 亞馬遜 **「掃射」（Strafe，Skill ID 26）** 的原版射箭音效，替換為融入聖休亞瑞空間殘響的 **六管格林火神砲機械旋轉啟動音 + 3,500 RPM 厚重連射聲 + 錯落黃銅彈殼落地與槍管迴旋尾音**。

> [!WARNING]
> **⚠️ 單機離線模式專用（Offline Single-Player Only）**
> 本 Mod 僅透過 D2R 官方支援的離線 `-mod D2RMM -txt` 資料表與 `.flac` 音訊機制運作，**不修改 `D2R.exe`、不注入任何 DLL、不改動任何傷害/攻速/幀數/彈道/彈藥消耗等戰鬥機制**。請僅在單機離線模式下使用，切勿於戰網（Battle.net）線上連線時強行掛載 Mod 啟動參數。

---

## ✨ 核心特性與底層原理

1. **🎯 100% 技能與傭兵物理隔離（絕不影響其他弓系技能）**：
   - 在原版 `skills.txt`（同時涵蓋 `global\excel\` 術士資料片表與 `global\excel\base\` 基礎表）中，`Strafe` 的伺服器端飛彈早已獨立為 `strafearrow` / `strafebolt`，但用戶端飛彈欄位 `cltmissilea` / `cltmissileb` 仍遺留指向與多重箭共用的 `multipleshotarrow` / `multipleshotbolt`。
   - 全表交叉掃描確認：`strafearrow`（`*ID=682`）與 `strafebolt`（`*ID=683`）在整個遊戲中**僅被亞馬遜的 `Strafe` 引用**，且其用戶端飛行、穿透與視覺模型參數與原飛彈 100% 一致。
   - 本 Mod 將 `Strafe` 用戶端飛彈精準歸位至 `strafearrow` / `strafebolt` 並綁定專屬音效群組（`amazon_strafe_minigun_1` ➔ `amazon_strafe_minigun_hd1..6`）：
     - **普通攻擊 & 第一章蘿格傭兵**（走 `arrow` / `bolt`）：**完全不受影響**
     - **多重箭**（走 `multipleshotarrow` / `multipleshotbolt`）：**完全不受影響**
     - **導引箭 / 魔法箭 / 冰火元素箭**：**完全不受影響**
   - 💡 **關於「周圍無怪時掃射空射」的原理解析**：在暗黑 2 引擎底層硬編碼（`srvstfunc=8 / cltstfunc=13`）中，當半徑 35 碼（約 1.5 個畫面）內沒有任何可鎖定目標時，掃射不會進入多發回滾連射序列，而是自動退化為射出 1 支普通箭矢（`arrow`）。由於 `arrow` 與普通攻擊及蘿格傭兵共用，空射單箭保持原版弓聲恰恰印證了物理隔離 100% 生效。

2. **⚡ 解除原版 4 幀吞音鎖 & 融入聖休亞瑞空間混音**：
   - **解除吞音**：原版弓箭音效在 `sounds.txt` 中設有 `Compound = 4`（同單位 4 幀冷卻抑制），導致 `2 幀 (80ms)` 或 `3 幀 (120ms)` 極速掃射時約一半箭矢被引擎靜音。本 Mod 為掃射專屬音組設定 `Group Size = 6, Compound = 0, Defer Inst = 0, Stop Inst = 0`，每一發掃射箭矢皆真實發聲。
   - **聲源錨定腳下（`Tracking = 0, Falloff = 2`）**：修正了一般飛彈 `TravelSound` 跟隨箭矢飛出畫面導致後半段連射與落地彈殼衰減消失的問題，槍口爆轟與彈殼聲始終穩定錨定於角色開火位置。
   - **原生環境融合 & 螢幕喇叭友善調音**：路由至原生技能空間總線 `sfx/player-skills_hd`（`Priority = 100, 3dSpread = 75`），自動套用當前地圖的雪原/地牢環境殘響，且**不觸發暴擊總線的側鏈壓音（Sidechain Ducking）**——背景音樂、怪物嘶吼、霜之新星觸發與命中音效同場自然呼吸。母帶針對螢幕內建喇叭與耳機做過雙重頻響校準，柔化 `1.8kHz–4kHz` 塑膠腔體刺耳頻段，補足 `115Hz–800Hz` 溫暖厚重的槍身鐵質感與地面早期反射。

3. **🔊 四段式 3,500 RPM 火神砲聲學設計（零合成器電子感）**：
   - **起手旋轉（`stsound`）**：3 組 `~0.23s` 實錄冷鋼六管凸輪加速嚙合音（設 `Defer Inst = 1, Compound = 6`，連續按住掃射絕不重複疊音）。
   - **3,500 RPM 連射撕裂聲（`BRRRRRRRRRRT` 等功率無縫拼接）**：暗黑 2 弓系掃射每 `3 幀 (120ms)` 射出 1 支箭（換算僅 `500 RPM`，若一箭只響一槍聽感類似慢速衝鋒槍）。本 Mod 在不改動任何遊戲幀數的前提下，於每支箭的 `120ms` 週期內排布 **7 發 `17.14ms` 間隔（`58.3 發/秒 = 3,500 RPM` M134 格林機槍標準戰術射速）** 的 `96kHz` 實錄大口徑火藥爆轟微脈衝，首尾施加 `sin² + cos² ≡ 1` 等功率餘弦交叉淡化窗（配合 `±2%` 穩速微音高），將連續箭矢無縫熔接成一條厚重金屬火舌。
   - **槍管慣性迴旋與黃銅彈殼落地尾音（`180..680ms`）**：6 組錯開時間軸的 `192kHz` 實錄黃銅彈殼石地二次/三次彈跳聲與凸輪減速棘輪聲。連射途中尾音被後續槍聲自然掩蔽；停火瞬間自動露出約 `0.45s` 的機械迴旋與彈殼叮噹收尾。

---

## 🚀 安裝指南（D2RMM 一鍵安裝）

### 1. 準備 D2RMM
1. 下載並安裝開源 Mod 管理器 **[D2RMM (Diablo II: Resurrected Mod Manager)](https://www.nexusmods.com/diablo2resurrected/mods/169)**（建議 `v1.7+ / v1.8+` 以完整支援 `3.4`《術士君臨》資料片）。
2. **備份與存檔繼承提示**：
   - 首次使用任何單機 Mod 前，建議先備份原版單機存檔資料夾：`C:\Users\<你的Windows使用者名稱>\Saved Games\Diablo II Resurrected`。
   - D2R 載入 `-mod D2RMM` 時預設讀取子資料夾 `Saved Games\Diablo II Resurrected\mods\D2RMM\`。若進入遊戲後角色列表為空，可在 D2RMM 中開啟複製原版單機存檔選項，或手動將原資料夾中的角色檔案（`.d2s` / `.d2i` 等）複製至 `mods\D2RMM\` 資料夾。

### 2. 安裝與設定本 Mod
1. 前往 GitHub [**Releases**](../../releases) 下載最新 `MinigunStrafe-D2RMM-v*.zip` 壓縮檔。
2. 將壓縮檔內的 **`MinigunStrafe`** 資料夾解壓縮至 `D2RMM\mods\` 目錄下，資料夾結構如下：
   ```text
   D2RMM/
   └── mods/
       └── MinigunStrafe/
           ├── mod.json
           ├── mod.js
           ├── LICENSE-CC0.txt
           └── hd/global/sfx/skill/amazon/*.flac
   ```
3. 開啟 D2RMM，勾選啟用 **`Minigun Strafe SFX (加特林火神炮扫射音效)`**。
4. 點擊該 Mod 右側設定圖示，可依個人聆聽設備自由調整：
   - **混音融合與音量檔位**：
     - `原生世界融合 (100% 推薦預設·不壓背景音·喇叭友善)`
     - `前排突出火力 (115% 保留空間融合·槍聲略靠前)`
     - `柔和背景融合 (80% 深夜長刷耐聽)`
     - `狂暴壓制整活檔 (150% 高優先級蓋全場娛樂效果)`
   - **掃射起手機械旋轉音**：`火神砲六管機械啟動音 (預設)` / `保留原版女亞馬遜起手吶喊` / `無起手音`
   - **同時對十字弓掃射生效**：預設開啟
   - **隨機微音高防機械感**：預設開啟（`±2%` 相位鎖定微調）
   - **相容懷舊畫質模式音效（`G` 鍵切換）**：預設開啟
5. 點擊右下角 **`Install Mods`**，接著點擊 **`Run D2R`**（或在離線啟動捷徑中加入 `-mod D2RMM -txt`）即可進入遊戲體驗（完整支援鍵鼠與手把操作）。

### 3. 與其他音效 Mod 的載入順序（如 Nexus `#423`）
- 若同時安裝了 Nexus Mods **`#423 Enhanced Effects and Sounds`**，只需在 D2RMM 清單中將 **`Minigun Strafe SFX` 拖曳至 `#423` 下方（後載入）** 即可完美共存：多重箭保留 `#423` 音效，掃射獨立切換為火神砲。

### 4. 無痕解除安裝
- 在 D2RMM 中取消勾選 **`Minigun Strafe SFX`** 並重新點擊一次 `Install Mods`（或直接不帶 `-mod D2RMM -txt` 參數啟動原版遊戲），即可 100% 無痕還原原版音效，對角色存檔無任何殘留或副作用。

---

## 🎧 音效試聽與原始碼建置

- **直接試聽**：儲存庫根目錄提供 [preview_10shot_strafe.wav](preview_10shot_strafe.wav)，下載後可直接播放試聽「起手機械旋轉 + 10 連發 3 幀掃射 `BRRRRRRT` + 槍管迴旋與黃銅彈殼落地收尾」的完整合成效果。
- **重建與自動化驗證**：
  - `tools/build_audio.py`：基於 Python 3 + `ffmpeg` 從 CC0 `96kHz / 192kHz 24-bit` 無損實錄母帶切片、等化、注入地面早期反射並產生 9 個 D2R 原生規格（`44.1kHz 16-bit Stereo`）`.flac` 音訊資產。
  - `tools/verify_mod.js`：基於 Node.js + `ffprobe` 模擬 D2RMM 執行環境，自動驗證 `global\excel\` 與 `global\excel\base\` 雙套資料表的欄位級物理隔離與零戰鬥數值竄改（支援本機完整解包表驗證及 `--ci` 模式自動化回歸測試）。
- **版本更新紀錄**：詳見 [CHANGELOG.zh-TW.md](CHANGELOG.zh-TW.md)。

---

## 📜 開源與音訊授權 (License)

本專案程式碼與混音成果採用 **[CC0 1.0 Universal (Public Domain)](MinigunStrafe/LICENSE-CC0.txt)** 公眾領域授權釋出；原始槍械射擊、槍機循環與黃銅彈殼實錄母帶源自 Ben Jaszczak 等人開源釋出的 **The Free Firearm Sound Library (CC0 1.0 Public Domain)**。
