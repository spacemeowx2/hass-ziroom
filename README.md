# 智爱家 (ZIHOME) for Home Assistant

[![通过HACS添加集成](https://my.home-assistant.io/badges/hacs_repository.svg)][hacs]

![](https://cdn.jsdelivr.net/gh/andrewsbarbaro/for-the-badge@master/public/badges/made-with-python.svg)
![](https://cdn.jsdelivr.net/gh/andrewsbarbaro/for-the-badge@master/public/badges/powered-by-electricity.svg)
![](https://cdn.jsdelivr.net/gh/andrewsbarbaro/for-the-badge@master/public/badges/makes-people-smile.svg)

本插件实现了智爱家（ZIHOME）智能家居设备的接入，可将自如智能设备自动接入[Home Assistant](https://www.home-assistant.io)。本插件能够控制灯、开关、插座、空调，能够自动更新设备的在线状态和实时状态，对于支持的设备能够显示门锁电量、功率、温度等数据。

目前测试已支持的设备包括：

| 设备 | 已测试的型号 |
| - | - |
| 灯 | 自如智能吸顶灯 45W、自如可调角度明装射灯 12W、自如洗墙暗装射灯 8W、自如智能灯带 70W |
| 空调 | 美的 1.5P 变频智能空调 |
| 开关 | 威士丹利零火一路开关 |
| 插座 | 鸿雁天际 10A USB 计量插座 |
| 门锁 | 摇光外门锁（ZigBee 版） |
| 网关 | 自如智能全屋智控网关 |
| 面板 | 自如全屏智控面板 Z-Touch1S |

如果您使用的设备不在列表中，欢迎提交 Issue 或 Pull Request。

本插件支持 Home Assistant 后台界面集成，无需编写 yaml 配置文件即可轻松将设备接入。

## 添加设备

首先在手机上下载「智爱家（ZIHOME）」App（或使用「自如」App 中的智能家居功能），并按照提示将家中的智能设备接入网络。本插件只支持通过手机号和密码登录。

添加设备后，您可以在 App 中设置好设备所处的房间（例如「客厅」「卧室」等）和设备名称（例如「吊灯」「灯带」等），本插件能够自动读取相关信息并显示在 Home Assistant 中。

## 安装插件

在将所有设备添加完成后，将本插件安装到 Home Assistant。

### 通过 HACS 安装

如果您使用 HACS，可以直接点击[安装链接][hacs]，然后按照提示操作即可。

### 手动安装

如果不使用 HACS，可以手动安装插件。具体方法是，先克隆这个仓库到部署 Home Assistant 的主机上：

```sh
git clone https://github.com/stevenjoezhang/hass-ziroom
```

然后，将其中的`custom_components/ziroom`子目录复制进 Home Assistant 的数据目录。例如，数据目录是`~/hass`，那么执行以下命令：

```sh
cp -r hass-ziroom/custom_components/ziroom ~/hass/custom_components
```

## 配置方式

安装完成后，重启 Home Assistant。待 Home Assistant 启动后，在「设置」菜单中点击「设备与服务」选项，在新界面中选择「添加集成」，搜索「智爱家」，按照提示操作即可。

添加集成时需要填写手机号和密码，并选择登录身份：

| 登录身份 | 说明 |
| - | - |
| 智爱家（ZIHOME）（默认） | 用这个身份登录，不会把您手机上的「自如」App 挤下线 |
| 自如（Ziroom） | 用这个身份登录，会把您手机上的「自如」App 挤下线 |
| 业主端 | 业主端账号使用 |

一个账号只能添加一次。账号下有多个家庭时，添加时选择一个，之后可以在集成选项里切换。

### 实体

| 平台 | 内容 |
| - | - |
| 灯 | 开关、亮度、色温 |
| 开关 | 智能开关、插座、网关指示灯、面板上的各种开关、空调干燥 |
| 空调 | 开关机、模式、目标温度、风速、上下摆风 |
| 选择器 | 面板上的多选一设置 |
| 传感器 | 设备上报的只读状态，例如门锁电量、室外温度、插座功率 |

设备离线时，对应的实体会显示为「不可用」。

### 选项

在集成选项中可以修改：家庭、轮询间隔、是否允许控制设备、是否启用实时状态推送。修改后会重新加载集成。

## 隐私

本插件不会上传任何数据。您的手机号和密码只保存在您自己的 Home Assistant 配置中，用于登录和登录失效后自动重新登录。

## 免责声明

请注意，对 Home Assistant 或本插件的使用可能带来安全风险。例如，通过 Home Assistant 自动化定时启动、关闭加热设备，可能因软硬件故障导致火灾风险。

本插件仅供研究学习使用。请您注意用电安全，本插件作者不对由使用该插件产生的任何后果负责。

[hacs]: https://my.home-assistant.io/redirect/hacs_repository/?owner=stevenjoezhang&repository=hass-ziroom&category=integration
