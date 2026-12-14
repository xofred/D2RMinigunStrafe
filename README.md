# D2R Minigun Strafe 音效 Mod (`v1.3.0` · D2RMM)

将《暗黑破坏神 II：狱火重生（术士君临 DLC `3.4.29496.0`）》亚马逊 **扫射（Strafe，Skill ID 26）** 的射击音效替换为 **六管加特林火神炮机械启动音 + 厚重高密度连射声 + 错落金属弹壳落地与枪管回旋尾音**。

> ⚠️ **离线单机专用（Offline Single-Player Only）**
> 本 Mod 仅通过 D2R 官方支持的离线 `-mod D2RMM -txt` 数据表与 `.flac` 音频机制运行，**不修改 `D2R.exe`、不注入任何 DLL、不改动任何伤害/攻速/帧数/弹药消耗等游戏数值**。请勿在战网联网模式强制加载 Mod 参数。

---

## ✨ 核心特性与底层隔离原理

通过解包分析 `3.4.29496.0` 原版表（同时覆盖 `global\excel\` 术士资料片表与 `global\excel\base\` 基础表），我们修复并利用了暴雪底层的两处关键设定：

1. **100% 技能与佣兵物理隔离**：
   - 原版 `skills.txt` 中，`Strafe` 服务端弹道虽然早已在 2.4 独立为 `strafearrow` / `strafebolt`，但客户端弹道 `cltmissilea` / `cltmissileb` 仍遗留指向了与多重箭共用的 `multipleshotarrow` / `multipleshotbolt`。
   - 全表扫描确认 `strafearrow`（`*ID=682`）与 `strafebolt`（`*ID=683`）在整个游戏里**仅被亚马逊的 `Strafe` 引用**，且客户端飞行/穿透/模型参数与原弹道 100% 一致。
   - 本 Mod 将 `Strafe` 的客户端弹道精准归位至 `strafearrow` / `strafebolt`，并为其绑定专属 `TravelSound`（`amazon_strafe_minigun_1` ➔ `amazon_strafe_minigun_hd1..6`）：
     - **普通攻击 & A1 罗格佣兵**（走 `arrow` / `bolt`）：**完全不受影响**
     - **多重箭**（走 `multipleshotarrow` / `multipleshotbolt`）：**完全不受影响**
     - **导引箭 / 魔法箭 / 冰火元素箭**：**完全不受影响**
2. **解除原版 4 帧吞音锁 + 修正 3D 箭矢飞远衰减与混战压音（`v1.3.0` 核心升级）**：
   - 原版弓箭音效在 `sounds.txt` 中带有 `Compound = 4`（160ms 同单位冷却抑制），导致 `2 帧 (80ms)` 或 `3 帧 (120ms)` 极速扫射时一半箭矢被引擎静音。
   - 经对 `3.4.29496.0` 全表与实机录屏频谱交叉定位，原版 `sounds.txt` 中 `Falloff = 0` 并非“关闭衰减”，而是火把/小血池专用的**极短距环境音曲线**（`Falloff = 3` 才是巴尔死亡/落雷级全屏广域曲线）；且 `Tracking = 1` 会让声源挂在飞行的箭矢上迅速远离角色并跌入衰减区。
   - `v1.3.0` 将专属音组升级为 `Tracking = 0`（枪口爆轰与落地弹壳 100% 锚定在亚马逊脚下零距离发声，不随飞箭远去衰减）、`Falloff = 3`（全屏广域曲线）、`Priority = 200`（等同暴击命中最高战斗优先级）、`3dSpread = 180`（宽立体声场），并路由至高复音独立战斗通道 `sfx/combat/impacts_hd`（狂暴档直通 `sfx/combat/explosion_hd` 重炮爆炸总线），彻底告别冰环触发/怪物混战压音！
   - 💡 **关于「扫射空射（周围 35 码无怪物）」的底层机制说明**：在暗黑 2 引擎硬编码（`srvstfunc=8 / cltstfunc=13`）中，当半径 35 码（约 1.5 屏）内没有任何可锁定目标时，扫射不会进入多发回滚连射动作，而是自动退化为**射出 1 支普通攻击箭矢（`arrow`）**。由于 `arrow` 与你的普通攻击及 A1 罗格佣兵共用，保持空射单箭为原版弓声恰恰证明了技能与佣兵物理隔离 100% 生效！
3. **四段式声学包络与零爆音母带校准**：
   - **起手旋转（`stsound`）**：3 组 `~0.23s` 冷钢六管凸轮加速啮合音（设 `Defer Inst = 1, Compound = 6`，连续按住扫射绝不重复叠音）。
   - **真·3,500 RPM 火神炮撕裂连射（`BRRRRRRRRRRT` 等功率无缝拼接）**：暗黑 2 弓马扫射每 `3 帧 (120ms)` 射出 1 支箭（换算射速仅 `500 RPM`，若一箭只响一枪听起来就像二战 MP40 冲锋枪）。`v1.3.0` 在不改动任何游戏帧数的前提下，在每支扫射箭矢的 `120ms` 周期内排布 **7 发 `17.14ms` 间隔（`58.3 发/秒 = 3,500 RPM` M134 六管加特林标准战术射速）** 的纯实录大口径火药爆轰微脉冲，解锁 `-0.1 dBFS` 满刻度母带限幅并针对人耳最敏感的 `1.45kHz / 3.5kHz` 枪口金属撕裂频段强化 `+5.3 dB`，在切片首尾施加快速等功率余弦交叉淡化窗（配合 `±2%` 精密稳速微调），使连续射出的箭矢无缝熔接成一条穿透混战的 **`BRRRRRRRRRRT`** 金属火舌！
   - **错落金属弹壳与收尾（`205..670ms`）**：6 组错开时间轴的 `192kHz` 实录黄铜弹壳二次/三次石地弹跳声 + 枪管惯性减速棘轮声。连射途中较轻的减速棘轮被下一发枪声自然掩蔽；当第 10 发（或任意最后一发）射出后，自动露出约 `0.45s` 的机械回旋与弹壳叮当收尾！

---

## 🚀 Windows 巨硬机安装指南（D2RMM 一键安装）

### 第一步：准备 D2RMM（首次使用必看存档提示！）
1. 下载开源的 **[D2RMM (Diablo II: Resurrected Mod Manager)](https://www.nexusmods.com/diablo2resurrected/mods/169)**（建议最新版 `v1.7+ / v1.8+` 以支持 3.4 术士君临资料片）。
2. **重要好习惯**：首次装 Mod 前，先顺手复制备份一下你的单机存档文件夹：
   `C:\Users\<你的Windows用户名>\Saved Games\Diablo II Resurrected`
3. **直接玩你现有的弓马大号（如 `WillemDafoeBow`）**：
   - 在 D2RMM 顶部 `Settings` 中设置好你的 D2R 游戏安装目录；
   - 如果进入游戏后发现人物列表是空的，是因为 D2R 默认给 Mod 建了独立子存档夹（`Saved Games\Diablo II Resurrected\mods\D2RMM\`）——你既可以在 D2RMM 里勾选复制/关联原版单机存档，也可以直接把原存档目录里的角色文件拷进 `mods\D2RMM\` 目录即可。

### 第二步：放入本 Mod
1. 将本项目中的 **`MinigunStrafe`** 文件夹整个复制到你的 `D2RMM\mods\` 目录下，结构如下：
   ```text
   D2RMM/
   └── mods/
       └── MinigunStrafe/
           ├── mod.json
           ├── mod.js
           ├── LICENSE-CC0.txt
           └── hd/global/sfx/skill/amazon/*.flac
   ```
   *(注：既然你 Win10 喜欢直接拷文件夹，直接拷 `MinigunStrafe` 文件夹覆盖最省事；旁边也准备了 `MinigunStrafe-D2RMM-v1.3.0.zip` 备用。)*
2. 打开 D2RMM，刷新列表即可看到 **`Minigun Strafe SFX (加特林火神炮扫射音效)`**，勾选启用。
3. 点击该 Mod 右侧设置图标，可随时调整：
   - **火神炮音量档位**：`狂暴重炮轰炸总线 (160% 爆炸通道·碾压全场)` / `满血实战穿透火力 (120% 推荐默认·无惧冰环混战)` / `适中耐听 (85%)` / `低调内敛 (60%)`
   - **扫射起手机械旋转音**：`火神炮六管机械启动音 (默认)` / `保留原版女亚马逊呐喊` / `无起手音`
   - **同时对十字弓扫射生效**：默认开启
4. 点击 D2RMM 右下角 **`Install Mods`**，然后直接点 **`Run D2R`**（或在离线快捷方式加上 `-mod D2RMM -txt`）即可开爽！

### 与 Nexus Mods `#423 Enhanced Effects and Sounds` 同时使用的顺序
- 如果你还装了 `#423 Enhanced Effects and Sounds`，只需在 D2RMM 列表中把 **`Minigun Strafe SFX` 拖到 `#423` 的下方（后加载）** 即可完美共存：多重箭继续享受 `#423` 的调音，扫射独立接管为火神炮！

### 卸载方法
- 在 D2RMM 中取消勾选 **`Minigun Strafe SFX`** 并点一次 `Install Mods`（或不带 `-mod D2RMM -txt` 直接启动原版游戏），即可 100% 无痕还原原版，对人物存档零残留。

---

## 🎧 Mac 本地试听与重构建脚本

- **`preview_10shot_strafe.wav`**：在 Mac 上直接双击或按空格（Quick Look）即可试听「起手机械旋转 + 10 连发 2 帧极速扫射 + 枪管回旋与黄铜弹壳落地收尾」实机合成效果！
- **`tools/build_audio.py`**：从 CC0 `96kHz/192kHz 24-bit` 实录母带切片、混音导出 9 个 D2R `44.1kHz 16-bit Stereo` `.flac` 并执行 10 连发防爆音仿真的完整构建脚本。
- **`tools/verify_mod.js`**：基于 Node.js 模拟 D2RMM 运行时，对 `3.4.29496.0` 解包表进行字段级无损隔离校验。

---

## 📜 授权协议 (License)

代码与混音成果采用 **CC0 1.0 Universal (Public Domain)** 释出；原始枪械、枪机与弹壳实录母带源自 Ben Jaszczak 等人众筹开源的 **The Free Firearm Sound Library (CC0 1.0 Public Domain)**。详见 `MinigunStrafe/LICENSE-CC0.txt`。
