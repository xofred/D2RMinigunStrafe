# 🔥 D2R Minigun Strafe（暗黑2重制版·亚马逊火神炮扫射音效 Mod）

> 🌐 **语言 / Language**：**🇨🇳 简体中文** | [🇹🇼 繁體中文](README.zh-TW.md) | [🇺🇸 English](README.en.md)

将 **《暗黑破坏神 II：重制版》（Diablo II: Resurrected，适配 `3.4.29496.0`《术士君临》DLC 及原版资料片）** 亚马逊 **「扫射」（Strafe，Skill ID 26）** 的原版射箭音效，替换为融入庇护之地空间混响的 **六管加特林火神炮机械旋转启动音 + 3,500 RPM 厚重连射声 + 错落黄铜弹壳落地与枪管回旋尾音**。

> [!WARNING]
> **⚠️ 离线单机专用（Offline Single-Player Only）**
> 本 Mod 仅通过 D2R 官方支持的离线 `-mod D2RMM -txt` 数据表与 `.flac` 音频机制运行，**不修改 `D2R.exe`、不注入任何 DLL、不改动任何伤害/攻速/帧数/弹道/弹药消耗等战斗机制**。请仅在离线单机模式下使用，勿在战网（Battle.net）在线联机时强行挂载 Mod 启动参数。

---

## ✨ 核心特性与底层原理

1. **🎯 100% 技能与佣兵物理隔离（绝不误伤其他弓系技能）**：
   - 在原版 `skills.txt`（含 `global\excel\` 术士资料片表与 `global\excel\base\` 基础表）中，`Strafe` 的服务端弹道早已独立为 `strafearrow` / `strafebolt`，但客户端弹道 `cltmissilea` / `cltmissileb` 仍遗留指向了与多重箭共用的 `multipleshotarrow` / `multipleshotbolt`。
   - 全表交叉扫描确认：`strafearrow`（`*ID=682`）与 `strafebolt`（`*ID=683`）在整个游戏中**仅被亚马逊的 `Strafe` 引用**，且其客户端飞行、穿透与视觉模型参数与原弹道 100% 一致。
   - 本 Mod 将 `Strafe` 客户端弹道精准归位至 `strafearrow` / `strafebolt` 并绑定专属音效组（`amazon_strafe_minigun_1` ➔ `amazon_strafe_minigun_hd1..6`）：
     - **普通攻击 & 第一章罗格佣兵**（走 `arrow` / `bolt`）：**完全不受影响**
     - **多重箭**（走 `multipleshotarrow` / `multipleshotbolt`）：**完全不受影响**
     - **导引箭 / 魔法箭 / 冰火元素箭**：**完全不受影响**
   - 💡 **关于「周围无怪时扫射空射」的原理解析**：在暗黑 2 引擎底层硬编码（`srvstfunc=8 / cltstfunc=13`）中，当半径 35 码（约 1.5 屏）内不存在任何可锁定目标时，扫射不会进入多发回滚连射序列，而是自动退化为射出 1 支普通箭矢（`arrow`）。由于 `arrow` 与普通攻击及罗格佣兵共用，空射单箭保持原版弓声恰恰印证了物理隔离 100% 生效。

2. **⚡ 解除原版 4 帧吞音锁 & 融入庇护之地空间混音**：
   - **解除吞音**：原版弓箭音效在 `sounds.txt` 中设有 `Compound = 4`（同单位 4 帧冷却抑制），导致 `2 帧 (80ms)` 或 `3 帧 (120ms)` 极速扫射时约一半箭矢被引擎静音。本 Mod 为扫射专属音组设置 `Group Size = 6, Compound = 0, Defer Inst = 0, Stop Inst = 0`，每一发扫射箭矢均真实发声。
   - **声源锚定脚下（`Tracking = 0, Falloff = 2`）**：修复了常规飞弹 `TravelSound` 跟随箭矢飞出屏幕导致后半段连射与落地弹壳衰减消失的问题，枪口爆轰与弹壳声始终稳定锚定在角色开火位置。
   - **原生环境融合 & 显示器音箱友好调音**：路由至原生技能空间总线 `sfx/player-skills_hd`（`Priority = 100, 3dSpread = 75`），自动接入当前地图的雪原/地牢环境混响，且**不触发暴击总线的侧链压音（Sidechain Ducking）**——背景音乐、怪物嘶吼、霜之新星触发与命中音效同场自然呼吸。母带针对显示器内置音箱与耳机做过双重频响校准，柔化 `1.8kHz–4kHz` 腔体刺耳频段，补足 `115Hz–800Hz` 温暖厚重的枪身铁质感与地面早期反射。

3. **🔊 四段式 3,500 RPM 火神炮声学设计（零合成器电子味）**：
   - **起手旋转（`stsound`）**：3 组 `~0.23s` 实录冷钢六管凸轮加速啮合音（设 `Defer Inst = 1, Compound = 6`，连续按住扫射绝不重复叠音）。
   - **3,500 RPM 连射撕裂声（`BRRRRRRRRRRT` 等功率无缝拼接）**：暗黑 2 弓系扫射每 `3 帧 (120ms)` 射出 1 支箭（换算仅 `500 RPM`，若一箭只响一枪听感类似慢速冲锋枪）。本 Mod 在不改动任何游戏帧数的前提下，在每支箭的 `120ms` 周期内排布 **7 发 `17.14ms` 间隔（`58.3 发/秒 = 3,500 RPM` M134 加特林标准战术射速）** 的 `96kHz` 实录大口径火药爆轰微脉冲，首尾施加 `sin² + cos² ≡ 1` 等功率余弦交叉淡化窗（配合 `±2%` 稳速微音高），将连续箭矢无缝熔接成一条厚重金属火舌。
   - **枪管惯性回旋与黄铜弹壳落地尾音（`180..680ms`）**：6 组错开时间轴的 `192kHz` 实录黄铜弹壳石地二次/三次弹跳声与凸轮减速棘轮声。连射途中尾音被后续枪声自然掩蔽；停火瞬间自动露出约 `0.45s` 的机械回旋与弹壳叮当收尾。

---

## 🚀 安装指南（D2RMM 一键安装）

### 1. 准备 D2RMM
1. 下载并安装开源 Mod 管理器 **[D2RMM (Diablo II: Resurrected Mod Manager)](https://www.nexusmods.com/diablo2resurrected/mods/169)**（推荐 `v1.7+ / v1.8+` 以完整支持 `3.4`《术士君临》资料片）。
2. **备份与存档继承提示**：
   - 首次使用任何单机 Mod 前，建议先备份原版单机存档目录：`C:\Users\<你的Windows用户名>\Saved Games\Diablo II Resurrected`。
   - D2R 加载 `-mod D2RMM` 时默认读取子目录 `Saved Games\Diablo II Resurrected\mods\D2RMM\`。若进入游戏后人物列表为空，可在 D2RMM 中开启复制原版单机存档选项，或手动将原目录中的角色文件（`.d2s` / `.d2i` 等）复制至 `mods\D2RMM\` 目录。

### 2. 安装与配置本 Mod
1. 前往 GitHub [**Releases**](../../releases) 下载最新 `MinigunStrafe-D2RMM-v*.zip` 压缩包。
2. 将压缩包内的 **`MinigunStrafe`** 文件夹解压至 `D2RMM\mods\` 目录下，目录结构如下：
   ```text
   D2RMM/
   └── mods/
       └── MinigunStrafe/
           ├── mod.json
           ├── mod.js
           ├── LICENSE-CC0.txt
           └── hd/global/sfx/skill/amazon/*.flac
   ```
3. 打开 D2RMM，勾选启用 **`Minigun Strafe SFX (加特林火神炮扫射音效)`**。
4. 点击该 Mod 右侧设置图标，可按个人听音设备自由调整：
   - **混音融合与音量档位**：
     - `原生世界融合 (100% 推荐默认·不压背景音·音箱友好)`
     - `前排突出火力 (115% 保留空间融合·枪声略靠前)`
     - `柔和背景融合 (80% 深夜长刷耐听)`
     - `狂暴压制整活档 (150% 高优先级盖全场娱乐效果)`
   - **扫射起手机械旋转音**：`火神炮六管机械启动音 (默认)` / `保留原版女亚马逊起手呐喊` / `无起手音`
   - **同时对十字弓扫射生效**：默认开启
   - **随机微音高防机械感**：默认开启（`±2%` 相位锁定微调）
   - **兼容怀旧画质模式音效（`G` 键切换）**：默认开启
5. 点击右下角 **`Install Mods`**，随后点击 **`Run D2R`**（或在离线启动快捷方式中添加 `-mod D2RMM -txt`）即可进入游戏体验（全面兼容键鼠与手柄操作）。

### 3. 与其他音效 Mod 的加载顺序（如 Nexus `#423`）
- 若同时安装了 Nexus Mods **`#423 Enhanced Effects and Sounds`**，只需在 D2RMM 列表中将 **`Minigun Strafe SFX` 拖动至 `#423` 下方（后加载）** 即可完美共存：多重箭保留 `#423` 音效，扫射独立切换为火神炮。

### 4. 无痕卸载
- 在 D2RMM 中取消勾选 **`Minigun Strafe SFX`** 并重新点击一次 `Install Mods`（或直接不带 `-mod D2RMM -txt` 参数启动原版客户端），即可 100% 无痕还原原版音效，对角色存档无任何残留或副作用。

---

## 🎧 音效试听与源码构建

- **直接试听**：仓库根目录提供 [preview_10shot_strafe.wav](preview_10shot_strafe.wav)，下载或克隆后可直接播放试听「起手机械旋转 + 10 连发 3 帧扫射 `BRRRRRRT` + 枪管回旋与黄铜弹壳落地收尾」的完整合成效果。
- **重构建与自动化校验**：
  - `tools/build_audio.py`：基于 Python 3 + `ffmpeg` 从 CC0 `96kHz / 192kHz 24-bit` 无损实录母带切片、均衡、注入地面早期反射并生成 9 个 D2R 原生规格（`44.1kHz 16-bit Stereo`）`.flac` 音频资产。
  - `tools/verify_mod.js`：基于 Node.js + `ffprobe` 模拟 D2RMM 运行时，自动验证 `global\excel\` 与 `global\excel\base\` 双套数据表的字段级物理隔离与零战斗数值篡改（支持本地完整解包表校验及 `--ci` 模式自动化回归校验）。
- **版本更新记录**：详见 [CHANGELOG.md](CHANGELOG.md)。

---

## 📜 开源与音频授权 (License)

本项目代码与混音成果采用 **[CC0 1.0 Universal (Public Domain)](MinigunStrafe/LICENSE-CC0.txt)** 公共领域协议释出；原始枪械射击、枪机循环与黄铜弹壳实录母带源自 Ben Jaszczak 等人开源释出的 **The Free Firearm Sound Library (CC0 1.0 Public Domain)**。
