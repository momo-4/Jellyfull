# Jellyfull - 适用于Jellyfin的媒体元数据刮削工具

Jellyfull 是一个用于Jellyfin的媒体元数据刮削工具，它可以从豆瓣、TMDB、TVDB、IMDB、Bangumi 等网站获取电影、电视剧、动漫等媒体的元数据信息，并生成 Jellyfin 可识别的 NFO 文件。
Jellyfull 目前只适用于简体中文环境，未来可能会支持更多语言。

## 使用之前

Jellyfull 生成的是 NFO 文件，**Jellyfin 默认不会读取它**。必须先在 Jellyfin 中为对应媒体库启用 NFO 元数据管理，否则本工具生成的所有元数据都不会生效。

在 Jellyfin 中：**控制台 → 媒体库 → 选中你的库 → 管理媒体库 → 元数据读取器（Metadata readers）→ 勾选 `Nfo` 并将其排在第一位**。

## 快速开始

### 普通用户

下载 `jellyfull.exe`，双击即可运行。

### 开发者 / 从源码运行

需要预先安装 [uv](https://docs.astral.sh/uv/)：
```cmd
git clone <the github repository>
cd /<your disk>/jellyfull
uv sync
uv run jellyfull
```

## 用法

<img src="docs/screenshot.png" alt="Jellyfull 图形界面" width="520">


启动后在同一个窗口里完成整个流程：

1. 选择媒体类型（电影 / 连续剧 / 电视单季）
2. 粘贴媒体的公开网址（支持豆瓣、IGDB、IMDB、TMDB、Bangumi 等链接）
3. 点击「获取并预览」，确认刮到的标题、年份、类型、演员等信息是否正确
4. 点击「选择…」选中电影文件或剧集文件夹
5. 点击「生成 NFO」，NFO 文件即写入对应目录

可以在「元数据语言」中选择简体中文、繁體中文、English、日本語或 한국어。该选项决定 NeoDB 返回的本地化标题；更改语言后需要重新获取元数据。

电影默认生成与视频同名的 NFO。若目录中已经存在 `movie.nfo`，Jellyfull 会要求你明确选择更新现有 `movie.nfo`、仍创建同名 NFO，或取消写入，不会静默制造优先级冲突。

### 直接调用模组

```python
from jellyfull import core

# 网址 -> NeoDB 元数据 -> 写入 NFO
data = core.fetch_metadata('https://movie.douban.com/subject/30291583/')
core.make_nfo(data=data, mode='tvshow', path=r'D:/我们由奇迹构成/')
```
如需更细的控制，也可以直接使用底层的 `retriever` 与 `maker`：
```python
from jellyfull import retriever, maker

r = retriever.NeoDBRetriever()
r1 = r.retrieve_from_url('https://movie.douban.com/subject/30291583/')
r2 = r.retrieve_from_uuid(mode='tv', uuid=r1.uuid)  # r2 是一个 NeoDBItem

m = maker.NfoMaker(r'D:/我们由奇迹构成/')
m.parse_from_neodb(data=r2, mode='tvshow')
m.make()
m.save()
```

## 认证（可选）

Jellyfull 默认以匿名方式调用 NeoDB 的公开 API，一般足够。如果遇到频繁限流，可在 [NeoDB 开发者页面](https://neodb.social/developer/) 生成一个个人访问令牌，并设置环境变量：
```cmd
set NEODB_TOKEN=<your token>   # Windows
export NEODB_TOKEN=<your token> # macOS / Linux
```
设置后请求会自动带上该令牌

## 打包为 Windows exe

如果想分发给不安装 Python 的用户，可以打包成单文件 exe：
```cmd
uv run python packaging/build.py
```
产物为 `dist/jellyfull.exe`（单文件、无控制台窗口，约 13 MB），双击即可运行。
- 版本号取自 `src/jellyfull/__init__.py` 的 `__version__`，会自动写入 exe 的文件属性（右键 → 属性 → 详细信息）。
- `iso639-1.tsv`、`iso639-3.tsv` 等数据文件已自动打包进去，无需额外操作。
- 该脚本仅在 Windows 上生成 exe；打包逻辑本身跨平台，在 macOS / Linux 上运行同样会产出对应平台的可执行文件（Windows 专属的版本资源会被自动忽略）。

## Jellyfull没有什么功能

- Jellyfull 不会自动刮削，需要手动输入网址，通过人脑代替文本识别
- Jellyfull 不支持批量刮削

## FAQ

#### 为什么要在有众多竞品的情况下开发Jellyfull？

- 精确的说，Jellyfull 并不是一个竞品，它只是一个简单的工具，用于解决 Jellyfin 在中文环境下的元数据刮削问题，毕竟在 Jellyfin 手动添加元数据挺累的。
- 不是所有人都背靠一个巨大的媒体库，其他工具试图解决大量数据的识别问题，而 Jellyfull 更在乎如何获得精确的元数据，故而尝试通过人脑代替机器识别（从媒体的公开网址出发）。
- 如果你是家庭用户或者想和你的朋友分享一些你感兴趣的媒体，那么 Jellyfull 可能是一个不错的选择。

#### 为什么要分成连续剧和电视单季？

Jellyfin 的元数据模型中，连续剧和电视单季是两种不同的类型，元数据会分别读取`tvshow.nfo`和`season.nfo`，因此需要分开处理。

#### Jellyfull如何支持公开网址的刮削？

- Jellyfull 使用了 NeoDB 的 API，通过网址获取媒体的 UUID，再通过 UUID 获取媒体的元数据信息。
- NeoDB 是一个开源项目和免费服务，旨在帮助用户管理、共享和发现 Fediverse 中文化产品（例如书籍、电影、音乐、播客、游戏和表演）的收藏、评论和评级。
更多信息请关注 neodb@mastodon.social

## 致谢

- [Jellyfin](https://github.com/jellyfin/jellyfin)
- [NeoDB](https://github.com/neodb-social/neodb)

## License

GNU General Public License v3.0 or later（GPL-3.0-or-later）
