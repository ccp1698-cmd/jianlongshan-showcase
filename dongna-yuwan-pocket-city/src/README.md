# 峒那屿湾 Pocket City v3 —— 底图设计源文件

线上地图：<https://ccp1698-cmd.github.io/jianlongshan-showcase/dongna-yuwan-pocket-city/>
（仓库里的 `dongna-yuwan-pocket-city/index.html`）

这套 `src/` 是生成线上地图的源码。**不要直接改 `index.html`
或 `pocket-city-dongna-yuwan-v3.html`，那是编译产物，改了下次构建就丢了。**

## 底图是怎么生成的

底图不是一张画好的图片文件，而是一张程序化渲染的位图，流程是：

1. `export-ref.html` 里有整张地图的绘制代码（河道、岛、路、树、房子、山、花、船……
   全是 Canvas 画的），`DATA` 是几何数据。
2. `cdp-export-clean-2x-ref.cjs` 用无头 Chrome 打开 `export-ref.html`，藏掉文字、圆点、
   车、船、航线、UI，截一张 4800×1660 的干净底图 PNG。
3. 把 PNG 转 base64，存进 `data/base_map_b64.txt`。
4. `build_full_v3.py` 把 `data/` 里的几何、文字、底图 base64 嵌进
   `template_full_v3.html`，生成 `pocket-city-dongna-yuwan-v3.html`。
5. 把生成的文件拷成 `index.html` 推到仓库，GitHub Pages 即上线。

注意：线上地图用的底图就是 `data/base_map_b64.txt` 里这一张。
**改风格必须重导底图再重建，只改代码不重导是看不到效果的。**

## 文件清单

| 文件 | 作用 |
|---|---|
| `build_full_v3.py` | 构建脚本：读 `data/`，拼出最终 HTML |
| `template_full_v3.html` | 最终页面的模板：地图交互逻辑、弹窗、定位、小助理、附近推荐。底图是 `DATA.baseMap` 里的一张位图，模板本身不画地形 |
| `export-ref.html` | 导出页，**底图风格的唯一画布**（见下） |
| `cdp-export-clean-2x-ref.cjs` | 无头 Chrome 导出干净底图的脚本 |
| `merge_river.py` / `contour.py` | 构建脚本的依赖：由 KML3 河岸线拼河道多边形 |

`data/`（全部输入数据）：

| 文件 | 作用 |
|---|---|
| `data_v15.json` | 46 个点位的名称 / 介绍（以官方导视图为准） |
| `dongna-yuwan-2.kml` | KML2：47 个点位、27 条路（点位坐标以它为准） |
| `dongna-yuwan-3-terrain.kml` | 地形 KML：4 条河岸线 + 15 个岛轮廓（几何来源） |
| `west_routes.json` / `moored_ang.json` | 西段航拍路线、停泊船角度 |
| `logo_b64.txt` | 景区 logo（base64 PNG） |
| `base_map_b64.txt` | 当前线上底图（4800×1660 PNG 的 base64，约 1.67MB） |

## 改底图风格：改这里

都在 `export-ref.html` 里：

- `renderGroundInto`（约 231 行起）——地面总装：纸底 `#fdfcf7` → 岛绿 `#b9de8f` →
  河水 `RIVER_BLUE` → 岸边白高光 → 路 → 桥 → 栈道。
- 河水颜色：`RIVER_BLUE = '#1ea6c8'`（约 194 行）。
- 岸边：河道描边 `rgba(255,255,255,0.55)` 宽 1.6，岛描边同色宽 1.2。
  沙滩边试验过，2026-11-29 已回滚，别再加沙色。
- 大马路 `drawHighway`：肩 `#c9a86a` 16 / 边 `#f7f3e8` 13 / 路面 `#e8d5a8` 11 /
  中线虚线 `#b08a3e` 1.6。
- 小路：`#a08a68` 4 + `#f2d492` 2.2。
- 栈道 `drawBoardwalk`：木边 `#8a6a42` / 木板 `#d9b47c`。
- 山 `drawCone`、方块树 `drawCubeTree` / `drawTree`（绿 / 杉 / 粉三档配色在函数里）、
  房子 `drawHouseAt`（屋顶 `#8a5a44`、墙 `#eef0e6`）、停车场 `drawParking`（蓝底白 P）、
  花 `drawFlower`（`FLOWER_COLORS` 六色）、桥 `drawBridge`、船 `paintBoat`、车 `paintCar`。
- 点位、标注、弹窗、定位、小助理、附近推荐不在底图里，在 `template_full_v3.html`；
  改那些不用重导底图。

## 重建命令

前置：python3 + `numpy` / `scipy` / `matplotlib`（`pip install numpy scipy matplotlib`）；
Node.js + Playwright Chromium（导出脚本里的 Chrome 路径是
`$HOME/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`，
装法：`npx playwright install chromium`，或改脚本里的 `CHROME` 路径）。

只改了模板 / 数据 / 文字（不动底图）：

```sh
python3 build_full_v3.py
# 生成 ../pocket-city-dongna-yuwan-v3.html，拷成 index.html 推上去
```

改了底图风格（`export-ref.html` 的画法）：

```sh
node cdp-export-clean-2x-ref.cjs file://$PWD/export-ref.html /tmp/new-base-2x.png
base64 -w 0 /tmp/new-base-2x.png > data/base_map_b64.txt
python3 build_full_v3.py
```

导出框是固定的（fit-all，4800×1660，
rect `[-1.439, -0.7827, 137.979, 47.4327]`），别改窗口尺寸，否则点位对不上底图。

**DATA 同步注意**：`export-ref.html` 里的 `DATA` 是构建产物 `DATA` 的快照（去掉了
`baseMap`）。改了几何输入（KML、`data_v15`、`west_routes`……）后，先跑一次构建，
再把生成文件里的 `const D={...};` 拷回 `export-ref.html`（去掉 `baseMap` 键），
否则重导出的底图会丢新几何（比如栈道）。

## 验证

- 构建会自检：河道 1582 点、ring 140/140、46 个点位；不通过会直接报错停下。
- 构建出的文件用浏览器打开，地址后加 `?selftest=1` 跑自检（46/46、0 报错才算过）。
- 线上是旧版时，在链接后加 `?v=N` 强制刷新（N 递增）。

## 别碰的东西

- `data/base_map_b64.txt.*-bak` 之类的备份不在这套源码里，别往仓库推。
- 仓库里 `dongna-yuwan-pocket-city/index.html` 是线上文件；`src/` 是源码；两个别混着改。
