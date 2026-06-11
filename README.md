# Edge TTS Python

基于微软Edge TTS服务的文本转语音命令行工具，支持多语言语音合成和自动翻译。

## 功能特点

- 使用微软Edge TTS高质量语音合成
- 支持数十种语言的语音生成
- 集成MyMemory翻译API，自动翻译输入文本
- 支持交互模式和命令行模式
- 可自定义语音选择和输出文件

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 交互模式

直接运行脚本，通过菜单引导选择语言、语音和输入文本：

```bash
python edge_tts_cli.py
```

### 命令行模式

```bash
# 中文文本生成阿拉伯语音
python edge_tts_cli.py "你好" -l ar

# 英文文本生成中文语音
python edge_tts_cli.py "Hello" -l zh-CN

# 不翻译，直接使用原文合成
python edge_tts_cli.py "你好" --no-translate

# 列出所有可用语言
python edge_tts_cli.py --list-languages

# 列出指定语言的可用语音
python edge_tts_cli.py --list-voices zh-CN
```

### 参数说明

| 参数 | 说明 |
|------|------|
| `text` | 要转换为语音的文本 |
| `-l, --language` | 目标语言代码（默认：zh-CN） |
| `-v, --voice` | 指定具体语音 |
| `-o, --output` | 输出文件名（默认：output.mp3） |
| `--no-translate` | 不翻译，直接使用原文合成 |
| `--list-languages` | 列出所有可用语言 |
| `--list-voices` | 列出指定语言的所有可用语音 |

## 示例

```bash
# 生成中文语音
python edge_tts_cli.py "你好，世界！"

# 生成日语语音
python edge_tts_cli.py "你好" -l ja

# 生成英语语音并指定输出文件名
python edge_tts_cli.py "Hello World" -l en -o hello.mp3
```

## 依赖库

- `edge-tts` >= 6.1.0：微软Edge TTS服务的Python封装
- `langdetect` >= 1.0.9：语言检测库
- `requests` >= 2.23.0：HTTP请求库，用于翻译API调用

## 输出文件

生成的MP3文件默认保存在脚本所在目录。

## 许可证

MIT License