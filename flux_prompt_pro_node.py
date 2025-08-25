# flux_prompt_pro_node.py
# ComfyUI custom node: Structured Prompt Builder (EN output)
# Author: FLUX Prompt Pro (custom)
# License: MIT

from typing import Dict, List, Tuple

# ---------- Helpers & data ----------

def strip_ascii(s: str) -> str:
    try:
        return s.encode("ascii", errors="ignore").decode("ascii")
    except Exception:
        return s

def clean(s: str) -> str:
    return (s or "").strip()

def join_comma(parts: List[str]) -> str:
    return ", ".join([p for p in parts if p])

def join_separ(sections: List[str]) -> str:
    return "\n\n— — —\n\n".join([s for s in sections if s])

def section(title: str, content: str) -> str:
    return f"{title}: {content}" if content else ""

def with_blank(options: List[str]) -> List[str]:
    # prepend empty option so default "" is valid for ComfyUI dropdowns
    return [""] + list(options)

# Pose dictionaries (EN<->RU)
POSE = {
    "stance": [
        ("standing","стоя"), ("sitting","сидя"), ("kneeling","на коленях"),
        ("crouching","на корточках"), ("lying","лёжа"), ("walking","идёт"),
        ("running","бежит"), ("jumping","прыжок"),
    ],
    "orientation": [
        ("front-facing","фронтально"), ("three-quarter left","три четверти влево"),
        ("three-quarter right","три четверти вправо"), ("left profile","левый профиль"),
        ("right profile","правый профиль"), ("back to camera (over-shoulder look)","спиной к камере (через плечо)"),
    ],
    "torso": [
        ("neutral","нейтральный"), ("slight forward","слегка вперёд"),
        ("deep forward","сильно вперёд"), ("slight backward","слегка назад"),
    ],
    "head": [
        ("neutral","нейтрально"), ("chin down","подбородок вниз"),
        ("chin up","подбородок вверх"), ("tilt left","наклон влево"),
        ("tilt right","наклон вправо"),
    ],
    "gaze": [
        ("to camera","в камеру"), ("off-camera left","влево вне кадра"),
        ("off-camera right","вправо вне кадра"), ("downward","вниз"),
        ("upward","вверх"), ("eyes closed","закрытые глаза"),
    ],
    "expression": [
        ("soft smile","мягкая улыбка"), ("neutral","нейтральное"),
        ("serious","серьёзное"), ("joyful","радостное"),
        ("seductive","соблазнительное"), ("contemplative","задумчивое"),
        ("surprised","удивление"),
    ],
    "arm": [
        ("down relaxed","опущена расслабленно"), ("hand on hip","рука на бедре"),
        ("akimbo","в бок"), ("crossed across chest","скрещена на груди"),
        ("reaching forward","тянется вперёд"), ("touching hair","касается волос"),
        ("in pocket","в кармане"), ("holding jacket","держит куртку"),
    ],
    "hands": [
        ("open relaxed","расслабленные раскрытые"), ("softly closed","слегка сжатые"),
        ("holding prop","держит предмет"), ("adjusting beanie","поправляет шапку"),
        ("glove tug","поправляет перчатку"),
    ],
    "legs": [
        ("together neutral","вместе нейтрально"), ("contrapposto left","контрапост влево"),
        ("contrapposto right","контрапост вправо"), ("step forward left","шаг вперёд левой"),
        ("step forward right","шаг вперёд правой"), ("crossed ankles","скрещены лодыжки"),
        ("wide stance","широкая стойка"),
    ],
    "spine": [
        ("straight","прямая"), ("S-curve","S-образная"), ("C-curve","C-образная"),
    ],
    "motion": [
        ("still","без движения"), ("slight motion","лёгкое движение"),
        ("dynamic motion","динамичное движение"),
    ],
}

CAMERA_MODELS = [
    "Canon EOS R5","Canon EOS R6 Mark II","Canon EOS 5D Mark IV","Nikon Z7 II","Nikon Z6 II",
    "Sony A7 IV","Sony A7R V","Sony A1","Fujifilm X-T5","Fujifilm X-H2","Panasonic Lumix S5 II","Leica Q3"
]

BOKEH = [
    ("creamy smooth bokeh (large round highlights, gradual falloff)", "Кремовый — крупные круглые хайлайты, плавный спад"),
    ("swirly bokeh (vintage Petzval-like swirl, center sharpness)", "Вихревой — винтажный свирл, резкий центр"),
    ("bubble bokeh (soap-bubble edges from specular highlights)", "Пузыри — мыльные края хайлайтов"),
    ("cat's-eye bokeh (elliptical edge highlights, vignette effect)", "Кошачий глаз — эллипсы по краям"),
    ("onion-ring bokeh (concentric rings inside highlights)", "Кольца лука — концентрические кольца"),
    ("hexagonal aperture bokeh (visible polygonal highlight shapes)", "Шестигранная диафрагма — полигональные"),
    ("snow sparkle bokeh (crisp specular glitter in snowflakes)", "Снежное мерцание — искристые точки"),
    ("anomalous bokeh (mixed shapes, creative artifacts)", "Аномальный — смешанные формы"),
]

DOF = [("shallow DoF","малая ГРИП"), ("medium DoF","средняя ГРИП"), ("deep DoF","большая ГРИП")]
ANGLE = [
    ("low angle (upward)","нижняя точка (вверх)"),
    ("eye level","уровень глаз"),
    ("high angle (downward)","верхняя точка (вниз)"),
    ("Dutch tilt","диагональный наклон"),
    ("close-up","крупный план"),
]

LIGHTING = [
    ("soft daylight","мягкий дневной свет"),
    ("overcast diffuse","рассеянный пасмурный"),
    ("golden hour glow","сияние золотого часа"),
    ("backlit rim light","контровый свет"),
    ("low-key dramatic","низкий-ключ драматичный"),
    ("high-key softbox","высокий-ключ софтбокс"),
    ("neon gels","неоновые гели"),
    ("volumetric beams","объёмные лучи"),
]

PALETTE = [
    ("neutral cool","нейтрально-холодная"),
    ("warm golden","тёплая золотистая"),
    ("teal and orange","teal and orange"),
    ("pastel","пастельная"),
    ("monochrome","монохром"),
]

COMPOSITION = [
    ("rule of thirds","правило третей"),
    ("central framing","центровая композиция"),
    ("leading lines","направляющие линии"),
    ("symmetry","симметрия"),
    ("negative space","негативное пространство"),
]

ASPECT = ["1:1","4:5","3:2","16:9","21:9","9:16"]

# Style taxonomy (flattened lists for ComfyUI)
STYLE_GROUPS = [
    "Photorealism","Cinematic","Portraiture","Fine art","Fantasy","Sci-Fi","3D / CGI","Illustration / 2D","Surreal"
]
STYLE_SUBGROUPS = [
    "Fashion editorial","Naturalistic","Modern","Classic film","Beauty","Character",
    "Painterly","Monochrome","Romantic","Epic","Cyberpunk","Futurist clean",
    "Real-time","Offline render","Painterly (2D)","Graphic","Dreamlike","Abstract",
]
STYLE_MICRO = [
    "Vogue-style gloss","Color-pop editorial","Minimal luxury",
    "Soft daylight","Overcast diffuse","Golden hour glow","Backlit rim light",
    "Teal & orange","High contrast","Neon gels","Anamorphic bokeh look",
    "Portra-like palette","Soft cine grain","Low-key chiaroscuro","Bleach bypass tone",
    "High-key softbox","Butterfly lighting","Clamshell lighting","Ringlight catchlights",
    "Split lighting","Rembrandt lighting","Loop lighting","Window light",
    "Soft pastel tonality","Impressionist color","Matte finish",
    "Rich grayscale","Deep matte black","Selenium-like tone",
    "Ethereal haze","Fairy lights bokeh","Pastel bloom",
    "High drama lighting","Mythic color grade","Volumetric beams",
    "Neon rain","Holographic glow","Chromatic aberration",
    "Sterile whites","Specular highlights","Glass reflections",
    "Game-engine realism","Dynamic GI","SSR reflections",
    "Path-traced realism","Subsurface skin","Microdetail displacement",
    "Digital oils","Watercolor wash","Ink linework",
    "Bold shapes","Flat shading","Halftone texture",
    "Soft focus dream","Fog veil","Iridescent hues",
    "Geometric fragments","Double exposure","Fragmented perspective",
]

def en_list(pairs: List[Tuple[str,str]]) -> List[str]:
    return [a for a,_ in pairs]

def ru_list(pairs: List[Tuple[str,str]]) -> List[str]:
    return [b for _,b in pairs]

def ru2en_map(pairs: List[Tuple[str,str]]) -> Dict[str,str]:
    return {b:a for a,b in pairs}

RU2EN = {
    "stance": ru2en_map(POSE["stance"]),
    "orientation": ru2en_map(POSE["orientation"]),
    "torso": ru2en_map(POSE["torso"]),
    "head": ru2en_map(POSE["head"]),
    "gaze": ru2en_map(POSE["gaze"]),
    "expression": ru2en_map(POSE["expression"]),
    "arm": ru2en_map(POSE["arm"]),
    "hands": ru2en_map(POSE["hands"]),
    "legs": ru2en_map(POSE["legs"]),
    "spine": ru2en_map(POSE["spine"]),
    "motion": ru2en_map(POSE["motion"]),
    "bokeh": ru2en_map(BOKEH),
    "dof": ru2en_map(DOF),
    "angle": ru2en_map(ANGLE),
    "lighting": ru2en_map(LIGHTING),
    "palette": ru2en_map(PALETTE),
    "composition": ru2en_map(COMPOSITION),
}

class StructuredPromptBuilderNode:
    """
    Structured Prompt Builder for ComfyUI.
    - UI language toggle (English / Русский) for dropdown labels (choose from EN or RU menus).
    - Final compiled prompt is always EN (optional ASCII-only stripping).
    - Pose is a single sentence in fixed order.
    - Sections: Character → Pose → Environment → Style → Lighting/Color → Camera → Composition → Negative.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "ui_language": (["English","Русский"], {"default":"English"}),
                "format": (["Multiline (sectioned)","Single line (compact)"], {"default":"Multiline (sectioned)"}),
                "ascii_only": ("BOOLEAN", {"default": True}),
                "character": ("STRING", {"multiline": True, "default": ""}),
                "environment": ("STRING", {"multiline": True, "default": ""}),
                "style_tags": ("STRING", {"multiline": False, "default": ""}),
                "camera_notes": ("STRING", {"multiline": False, "default": ""}),
                "grading": ("STRING", {"multiline": False, "default": ""}),
                "negative": ("STRING", {"multiline": False, "default": ""}),
            },
            "optional": {
                # Pose (choose EN *or* RU; output is EN)
                "stance_en": (with_blank(en_list(POSE["stance"])), {"default": ""}),
                "orientation_en": (with_blank(en_list(POSE["orientation"])), {"default": ""}),
                "torso_en": (with_blank(en_list(POSE["torso"])), {"default": ""}),
                "head_en": (with_blank(en_list(POSE["head"])), {"default": ""}),
                "gaze_en": (with_blank(en_list(POSE["gaze"])), {"default": ""}),
                "expression_en": (with_blank(en_list(POSE["expression"])), {"default": ""}),
                "left_arm_en": (with_blank(en_list(POSE["arm"])), {"default": ""}),
                "right_arm_en": (with_blank(en_list(POSE["arm"])), {"default": ""}),
                "hands_en": (with_blank(en_list(POSE["hands"])), {"default": ""}),
                "legs_en": (with_blank(en_list(POSE["legs"])), {"default": ""}),
                "spine_en": (with_blank(en_list(POSE["spine"])), {"default": ""}),
                "motion_en": (with_blank(en_list(POSE["motion"])), {"default": ""}),
                "stance_ru": (with_blank(ru_list(POSE["stance"])), {"default": ""}),
                "orientation_ru": (with_blank(ru_list(POSE["orientation"])), {"default": ""}),
                "torso_ru": (with_blank(ru_list(POSE["torso"])), {"default": ""}),
                "head_ru": (with_blank(ru_list(POSE["head"])), {"default": ""}),
                "gaze_ru": (with_blank(ru_list(POSE["gaze"])), {"default": ""}),
                "expression_ru": (with_blank(ru_list(POSE["expression"])), {"default": ""}),
                "left_arm_ru": (with_blank(ru_list(POSE["arm"])), {"default": ""}),
                "right_arm_ru": (with_blank(ru_list(POSE["arm"])), {"default": ""}),
                "hands_ru": (with_blank(ru_list(POSE["hands"])), {"default": ""}),
                "legs_ru": (with_blank(ru_list(POSE["legs"])), {"default": ""}),
                "spine_ru": (with_blank(ru_list(POSE["spine"])), {"default": ""}),
                "motion_ru": (with_blank(ru_list(POSE["motion"])), {"default": ""}),
                "pose_notes": ("STRING", {"multiline": False, "default": ""}),

                # Style (3-level)
                "style_group": (with_blank(STYLE_GROUPS), {"default": ""}),
                "style_subgroup": (with_blank(STYLE_SUBGROUPS), {"default": ""}),
                "style_micro": (with_blank(STYLE_MICRO), {"default": ""}),

                # Camera / Lighting / etc
                "dof_en": (with_blank(en_list(DOF)), {"default": ""}),
                "dof_ru": (with_blank(ru_list(DOF)), {"default": ""}),
                "angle_en": (with_blank(en_list(ANGLE)), {"default": ""}),
                "angle_ru": (with_blank(ru_list(ANGLE)), {"default": ""}),
                "focal_mm": ("INT", {"default": 0, "min": 0, "max": 400, "step": 1}),
                "aperture": ("STRING", {"default": ""}),
                "camera_model": (with_blank(CAMERA_MODELS), {"default": ""}),
                "bokeh_en": (with_blank(en_list(BOKEH)), {"default": ""}),
                "bokeh_ru": (with_blank(ru_list(BOKEH)), {"default": ""}),
                "lighting_en": (with_blank(en_list(LIGHTING)), {"default": ""}),
                "lighting_ru": (with_blank(ru_list(LIGHTING)), {"default": ""}),
                "palette_en": (with_blank(en_list(PALETTE)), {"default": ""}),
                "palette_ru": (with_blank(ru_list(PALETTE)), {"default": ""}),
                "composition_en": (with_blank(en_list(COMPOSITION)), {"default": ""}),
                "composition_ru": (with_blank(ru_list(COMPOSITION)), {"default": ""}),
                "aspect_ratio": (with_blank(ASPECT), {"default": ""}),

                "tone": (["","concise","descriptive","cinematic","editorial","poetic"], {"default": ""}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "run"
    CATEGORY = "Text/FLUX Prompt Pro"

    # ---- internal helpers ----
    def _pick_lang(self, ui_lang: str) -> str:
        return "ru" if ui_lang == "Русский" else "en"

    def _map_ru_en(self, ru_en_dict: Dict[str,str], value: str) -> str:
        if not value:
            return ""
        return ru_en_dict.get(value, value)

    def _get_choice(self, ui_lang: str, en_value: str, ru_value: str, kind: str) -> str:
        lang = self._pick_lang(ui_lang)
        if lang == "ru":
            return self._map_ru_en(RU2EN.get(kind, {}), ru_value)
        return en_value

    def _pose_sentence(self, ui_lang: str, inputs: Dict[str, str]) -> str:
        parts = []
        stance = self._get_choice(ui_lang, inputs.get("stance_en",""), inputs.get("stance_ru",""), "stance")
        orientation = self._get_choice(ui_lang, inputs.get("orientation_en",""), inputs.get("orientation_ru",""), "orientation")
        torso = self._get_choice(ui_lang, inputs.get("torso_en",""), inputs.get("torso_ru",""), "torso")
        head = self._get_choice(ui_lang, inputs.get("head_en",""), inputs.get("head_ru",""), "head")
        gaze = self._get_choice(ui_lang, inputs.get("gaze_en",""), inputs.get("gaze_ru",""), "gaze")
        expression = self._get_choice(ui_lang, inputs.get("expression_en",""), inputs.get("expression_ru",""), "expression")
        left_arm = self._get_choice(ui_lang, inputs.get("left_arm_en",""), inputs.get("left_arm_ru",""), "arm")
        right_arm = self._get_choice(ui_lang, inputs.get("right_arm_en",""), inputs.get("right_arm_ru",""), "arm")
        hands = self._get_choice(ui_lang, inputs.get("hands_en",""), inputs.get("hands_ru",""), "hands")
        legs = self._get_choice(ui_lang, inputs.get("legs_en",""), inputs.get("legs_ru",""), "legs")
        spine = self._get_choice(ui_lang, inputs.get("spine_en",""), inputs.get("spine_ru",""), "spine")
        motion = self._get_choice(ui_lang, inputs.get("motion_en",""), inputs.get("motion_ru",""), "motion")
        notes = clean(inputs.get("pose_notes",""))

        if stance: parts.append(stance)
        if orientation: parts.append(orientation)
        if torso: parts.append(f"{torso} torso")
        if head: parts.append(f"{head} head")
        if gaze: parts.append(f"gaze {gaze}")
        if expression: parts.append(f"expression {expression}")
        if left_arm: parts.append(f"left arm {left_arm}")
        if right_arm: parts.append(f"right arm {right_arm}")
        if hands: parts.append(f"hands {hands}")
        if legs: parts.append(f"legs {legs}")
        if spine: parts.append(f"{spine} spine")
        if motion: parts.append(motion)

        core = join_comma(parts)
        return join_comma([core, notes]) if notes else core

    def _style_text(self, inputs: Dict[str,str]) -> str:
        return join_comma([
            clean(inputs.get("style_group","")),
            clean(inputs.get("style_subgroup","")),
            clean(inputs.get("style_micro","")),
            clean(inputs.get("style_tags","")),
        ])

    def _lighting_text(self, ui_lang: str, inputs: Dict[str,str]) -> str:
        lighting = self._get_choice(ui_lang, inputs.get("lighting_en",""), inputs.get("lighting_ru",""), "lighting")
        palette  = self._get_choice(ui_lang, inputs.get("palette_en",""), inputs.get("palette_ru",""), "palette")
        grading  = clean(inputs.get("grading",""))
        return join_comma([lighting, palette, grading])

    def _camera_text(self, ui_lang: str, inputs: Dict[str,str]) -> str:
        dof    = self._get_choice(ui_lang, inputs.get("dof_en",""), inputs.get("dof_ru",""), "dof")
        angle  = self._get_choice(ui_lang, inputs.get("angle_en",""), inputs.get("angle_ru",""), "angle")
        focal  = int(inputs.get("focal_mm", 0) or 0)
        fstr   = f"{focal}mm" if focal > 0 else ""
        aperture = clean(inputs.get("aperture",""))
        model    = clean(inputs.get("camera_model",""))
        bokeh    = self._get_choice(ui_lang, inputs.get("bokeh_en",""), inputs.get("bokeh_ru",""), "bokeh")
        notes    = clean(inputs.get("camera_notes",""))

        return join_comma([
            f"Camera {model}" if model else "",
            fstr, aperture, angle, dof,
            f"bokeh {bokeh}" if bokeh else "",
            notes
        ])

    def _composition_text(self, ui_lang: str, inputs: Dict[str,str]) -> str:
        composition = self._get_choice(ui_lang, inputs.get("composition_en",""), inputs.get("composition_ru",""), "composition")
        aspect = clean(inputs.get("aspect_ratio",""))
        return join_comma([composition, f"AR {aspect}" if aspect else ""])

    def run(self, **kwargs):
        ui_language = kwargs.get("ui_language","English")
        ascii_only  = bool(kwargs.get("ascii_only", True))
        fmt         = kwargs.get("format","Multiline (sectioned)")

        character   = clean(kwargs.get("character",""))
        environment = clean(kwargs.get("environment",""))
        style_tags  = clean(kwargs.get("style_tags",""))
        camera_notes= clean(kwargs.get("camera_notes",""))
        grading     = clean(kwargs.get("grading",""))
        negative    = clean(kwargs.get("negative",""))
        tone        = clean(kwargs.get("tone",""))

        pose = self._pose_sentence(ui_language, kwargs)
        style = self._style_text({**kwargs, "style_tags": style_tags})
        lighting_color = self._lighting_text(ui_language, {**kwargs, "grading": grading})
        camera = self._camera_text(ui_language, {**kwargs, "camera_notes": camera_notes})
        composition = self._composition_text(ui_language, kwargs)

        sections = [
            section("Character", character),
            section("Pose", pose),
            section("Environment", environment),
            section("Style", style),
            section("Lighting / Color", lighting_color),
            section("Camera", camera),
            section("Composition", composition),
            section("Negative", negative),
        ]

        if fmt.startswith("Multiline"):
            prompt = join_separ(sections)
            if tone:
                prompt = join_separ([prompt, f"Tone: {tone}"])
        else:
            oneline = " | ".join([s for s in sections if s])
            if tone:
                oneline += f" | Tone: {tone}"
            prompt = oneline

        if ascii_only:
            prompt = strip_ascii(prompt)

        return (prompt,)

NODE_CLASS_MAPPINGS = {
    "StructuredPromptBuilderNode": StructuredPromptBuilderNode
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "StructuredPromptBuilderNode": "Structured Prompt Builder (EN output)"
}
