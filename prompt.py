#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图像转3D STL生成流程的提示模板
包含所有用于流程的提示字符串，便于修改
"""

# 风格装饰
Q_STYLE_DECORATION = """
将徽章装饰为Q版风格：柔和圆润的边框，带有小爱心/星星等可爱元素，
以及充满童趣的背景图案。使主体比例略显夸张和可爱，
同时保持所有细节浅浮雕且与底座相连。
"""

REALISTIC_STYLE_DECORATION = """
添加精致的装饰性边框，并根据照片主题（如星星、波浪、几何图案）雕刻浅浮雕背景花纹。
这些装饰应当浅显、细腻，不喧宾夺主，不影响主体表现。
"""

# 主提示模板
def get_main_prompt(style_decoration: str) -> str:
    """
    生成3D浮雕徽章制作的主提示

    参数:
        style_decoration: 使用的风格装饰文本

    返回:
        完整的提示字符串
    """
    return f"""
修改后的提示词

根据上传的图片，创建一个高分辨率的3D国庆主题手办模型。

整体形状：

立体 Q版/雕刻感的手办，主体稳固站立在一个较大的圆形或方形底座上（直径/宽度 ≥ 80mm，厚度 6-10mm），确保模型稳定性。

结构与造型：

主体为人物或吉祥物的浅浮雕+立体雕刻结合，整体高度较大（约 10-15cm）。

国庆主题元素：雕刻或融入国旗（五星红旗）、和平鸽、红色缎带、节日装饰等。

国旗与和平鸽需要与主体及底座融合，避免悬空或断开。

服饰、配饰（帽子、红领巾、徽章等）要与身体或背景融合，不能悬空。

底座与背景：

底座为实心，厚度 ≥ 6mm。

背景或底座上可有“国庆”“10.1”“五星”等雕刻浅浮雕图案。

整体保证没有孔洞、细长悬空部分，所有细节都与主体相连。

厚度与规则：

模型为实心，最小厚度 ≥ 2mm。

细节层次分明：主体比背景高 3-6mm，背景装饰略浅。

总浮雕深度不超过整体厚度的 15%。

风格：

节日感、喜庆氛围，红色为主调。

表面为哑光雕刻质感，细节清晰，具有层次。

渲染视角：

单一 3/4 角度工作室渲染，白色背景。

清晰展示手办的整体形态、边框、雕刻细节，以及国庆元素。
"""

# 风格专用提示生成器
def get_q_style_prompt() -> str:
    """获取Q版风格装饰的提示"""
    return get_main_prompt(Q_STYLE_DECORATION)

def get_realistic_style_prompt() -> str:
    """获取写实风格装饰的提示"""
    return get_main_prompt(REALISTIC_STYLE_DECORATION)

# 风格映射
STYLE_PROMPTS = {
    "q_style": get_q_style_prompt,
    "realistic": get_realistic_style_prompt
}

def get_prompt_for_style(style: str) -> str:
    """
    获取指定风格的完整提示

    参数:
        style: 风格名称（"q_style" 或 "realistic"）

    返回:
        对应风格的完整提示字符串

    异常:
        ValueError: 如果风格不被支持
    """
    if style not in STYLE_PROMPTS:
        raise ValueError(f"无效风格: {style}，请选择 {list(STYLE_PROMPTS.keys())} 之一")
    
    return STYLE_PROMPTS[style]()
