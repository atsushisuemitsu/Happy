# Debian/Ubuntu パッケージインストールガイド

Harry Command Assistantで一般的に使用されるPythonライブラリのインストール方法

## 推奨システムパッケージ

```bash
# 基本的なPythonライブラリ
sudo apt-get update
sudo apt-get install -y python3-requests python3-bs4 python3-lxml

# 科学計算・データ分析
sudo apt-get install -y python3-numpy python3-pandas python3-matplotlib python3-scipy

# 画像処理
sudo apt-get install -y python3-pil python3-opencv

# ウェブフレームワーク
sudo apt-get install -y python3-flask python3-django

# その他の有用なライブラリ
sudo apt-get install -y python3-psutil python3-yaml python3-dateutil
```

## パッケージマッピング

| Pythonモジュール | Debianパッケージ |
|----------------|----------------|
| requests       | python3-requests |
| bs4/BeautifulSoup | python3-bs4 |
| PIL/Pillow     | python3-pil |
| cv2/OpenCV     | python3-opencv |
| numpy          | python3-numpy |
| pandas         | python3-pandas |
| matplotlib     | python3-matplotlib |
| scipy          | python3-scipy |
| sklearn        | python3-sklearn |
| flask          | python3-flask |
| django         | python3-django |
| psutil         | python3-psutil |
| yaml           | python3-yaml |
| lxml           | python3-lxml |

## 手動インストール方法

1. **システムパッケージ優先**:
   ```bash
   sudo apt-get install python3-<package-name>
   ```

2. **pipでフォールバック** (Debian 12+):
   ```bash
   pip install --break-system-packages <package-name>
   ```

3. **仮想環境推奨**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install <package-name>
   ```

## Harry内での自動処理

Harryは以下の順序で自動インストールを試行します:

1. Debianパッケージでのインストール (sudo必要)
2. pip --break-system-packages でのインストール
3. 失敗時は仮想環境使用を推奨

ユーザーはインストール方法を選択でき、失敗時も続行可能です。