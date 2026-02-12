from PIL import Image, ImageDraw
import os

def create_beagle_icon():
    """ビーグル犬のアイコンを作成"""
    # 256x256のアイコンを作成
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 背景円（明るい茶色）
    bg_color = (210, 180, 140)  # タン色
    draw.ellipse([10, 10, size-10, size-10], fill=bg_color, outline=(139, 69, 19), width=3)
    
    # 顔の輪郭（白とベージュ）
    face_color = (255, 248, 220)  # コーンシルク色
    face_x, face_y = size//2, size//2 + 10
    face_w, face_h = 80, 70
    draw.ellipse([face_x-face_w, face_y-face_h, face_x+face_w, face_y+face_h], 
                 fill=face_color, outline=(139, 69, 19), width=2)
    
    # 耳（垂れ耳、茶色）
    ear_color = (139, 69, 19)  # サドルブラウン
    # 左耳
    draw.ellipse([face_x-face_w-10, face_y-face_h+10, face_x-face_w+30, face_y-10], 
                 fill=ear_color, outline=(101, 67, 33), width=2)
    # 右耳
    draw.ellipse([face_x+face_w-30, face_y-face_h+10, face_x+face_w+10, face_y-10], 
                 fill=ear_color, outline=(101, 67, 33), width=2)
    
    # 鼻と口（黒）
    nose_color = (0, 0, 0)
    nose_x, nose_y = face_x, face_y + 10
    # 鼻
    draw.ellipse([nose_x-8, nose_y-5, nose_x+8, nose_y+8], fill=nose_color)
    # 口
    draw.arc([nose_x-20, nose_y+5, nose_x+20, nose_y+25], start=0, end=180, fill=nose_color, width=3)
    
    # 目（黒）
    eye_color = (0, 0, 0)
    eye_y = face_y - 20
    # 左目
    draw.ellipse([face_x-25, eye_y-8, face_x-10, eye_y+8], fill=eye_color)
    # 右目
    draw.ellipse([face_x+10, eye_y-8, face_x+25, eye_y+8], fill=eye_color)
    
    # 目のハイライト（白）
    highlight_color = (255, 255, 255)
    # 左目のハイライト
    draw.ellipse([face_x-22, eye_y-5, face_x-17, eye_y], fill=highlight_color)
    # 右目のハイライト
    draw.ellipse([face_x+13, eye_y-5, face_x+18, eye_y], fill=highlight_color)
    
    # 眉毛的な模様（茶色）
    eyebrow_color = (139, 69, 19)
    # 左眉
    draw.ellipse([face_x-35, eye_y-25, face_x-5, eye_y-15], fill=eyebrow_color)
    # 右眉
    draw.ellipse([face_x+5, eye_y-25, face_x+35, eye_y-15], fill=eyebrow_color)
    
    # ICOファイルとして保存（複数サイズ）
    icon_sizes = [256, 128, 64, 48, 32, 16]
    images = []
    
    for icon_size in icon_sizes:
        if icon_size == 256:
            images.append(img)
        else:
            resized = img.resize((icon_size, icon_size), Image.Resampling.LANCZOS)
            images.append(resized)
    
    # ICOファイルとして保存
    ico_path = "beagle_icon.ico"
    images[0].save(ico_path, format='ICO', sizes=[(img.width, img.height) for img in images])
    
    # PNGファイルとしても保存（確認用）
    png_path = "beagle_icon.png"
    img.save(png_path, format='PNG')
    
    print(f"ビーグル犬のアイコンを作成しました:")
    print(f"  ICO: {ico_path}")
    print(f"  PNG: {png_path}")
    
    return ico_path

if __name__ == "__main__":
    create_beagle_icon()