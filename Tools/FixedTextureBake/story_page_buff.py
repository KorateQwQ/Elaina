from pathlib import Path

from PIL import Image


root = Path(__file__).resolve().parents[2]
art = root / "ElainaModSkills/Skills/AshenWitch"
background = Image.open(root / "Buffs/NullBuffBackGround.png").convert("RGBA")
portrait = Image.open(art / "AshenWitchSkill2.png").convert("RGBA")
portrait.thumbnail((28, 28), Image.Resampling.LANCZOS)
background.alpha_composite(portrait, ((32 - portrait.width) // 2, (32 - portrait.height) // 2))
background.save(art / "NextPage.png")
