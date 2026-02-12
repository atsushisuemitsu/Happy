#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import platform
import sys
import subprocess

try:
    import psutil
except ImportError:
    psutil = None

try:
    import distro
except ImportError:
    distro = None

def get_system_info():
    """詳細なシステム情報を取得"""
    try:
        system_info = {
            "os": platform.system(),
            "os_version": platform.version(),
            "os_release": platform.release(),
            "architecture": platform.architecture()[0],
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": sys.version,
            "python_implementation": platform.python_implementation(),
        }
        
        # OS固有の詳細情報を取得
        if platform.system() == "Linux":
            try:
                if distro:
                    # distroライブラリを使用してLinuxディストリビューション情報を取得
                    system_info["linux_distro"] = distro.name()
                    system_info["linux_version"] = distro.version()
                    system_info["linux_codename"] = distro.codename()
                    system_info["linux_id"] = distro.id()
                else:
                    raise ImportError("distro library not available")
            except Exception as e:
                # distroが利用できない場合の代替手段
                try:
                    with open('/etc/os-release', 'r') as f:
                        os_release = f.read()
                        for line in os_release.split('\n'):
                            if line.startswith('PRETTY_NAME='):
                                system_info["linux_distro"] = line.split('=', 1)[1].strip('"')
                                break
                except:
                    system_info["linux_distro"] = "Unknown Linux"
        
        # システムリソース情報
        try:
            if psutil:
                system_info["cpu_count"] = psutil.cpu_count()
                system_info["memory_total"] = f"{psutil.virtual_memory().total // (1024**3)}GB"
            else:
                system_info["cpu_count"] = "Unknown (psutil not available)"
                system_info["memory_total"] = "Unknown (psutil not available)"
        except Exception as e:
            print(f"システムリソース情報取得エラー: {e}")
        
        # パッケージマネージャー情報
        package_managers = []
        if platform.system() == "Linux":
            # 各パッケージマネージャーの存在確認
            managers_to_check = ["apt", "yum", "dnf", "pacman", "zypper", "snap", "flatpak"]
            for manager in managers_to_check:
                try:
                    subprocess.run([manager, "--version"], capture_output=True, timeout=2)
                    package_managers.append(manager)
                except:
                    pass
        
        system_info["package_managers"] = package_managers
        
        return system_info
        
    except Exception as e:
        print(f"システム情報取得エラー: {e}")
        # 最低限の情報を返す
        return {
            "os": platform.system(),
            "os_version": platform.version(),
            "architecture": platform.architecture()[0],
            "python_version": sys.version.split()[0]
        }

def format_system_info_for_ai(system_info):
    """AI用にシステム情報をフォーマット"""
    try:
        formatted_info = []
        
        # 基本OS情報
        os_name = system_info.get("os", "Unknown")
        if os_name == "Linux" and "linux_distro" in system_info:
            os_info = f"{system_info['linux_distro']} {system_info.get('linux_version', '')}"
            if system_info.get('linux_codename'):
                os_info += f" ({system_info['linux_codename']})"
        else:
            os_info = f"{os_name} {system_info.get('os_release', '')}"
        
        formatted_info.append(f"OS: {os_info}")
        formatted_info.append(f"Architecture: {system_info.get('architecture', 'Unknown')}")
        
        # Python情報
        python_version = system_info.get('python_version', '').split()[0]
        python_impl = system_info.get('python_implementation', '')
        formatted_info.append(f"Python: {python_impl} {python_version}")
        
        # パッケージマネージャー
        if system_info.get('package_managers'):
            formatted_info.append(f"Package Managers: {', '.join(system_info['package_managers'])}")
        
        return " | ".join(formatted_info)
        
    except Exception as e:
        print(f"システム情報フォーマットエラー: {e}")
        return f"OS: {platform.system()} | Python: {sys.version.split()[0]}"

if __name__ == "__main__":
    print("=== システム情報取得テスト ===")
    
    # 必要なライブラリの確認
    print(f"psutil available: {psutil is not None}")
    print(f"distro available: {distro is not None}")
    print()
    
    # システム情報取得
    system_info = get_system_info()
    
    print("詳細システム情報:")
    for key, value in system_info.items():
        if isinstance(value, list):
            print(f"  {key}: {', '.join(value) if value else 'None'}")
        else:
            print(f"  {key}: {value}")
    
    print()
    
    # AI用フォーマット
    formatted = format_system_info_for_ai(system_info)
    print("AI送信用フォーマット:")
    print(f"  {formatted}")