# StoryVerse Tamil — Character Model & Rigging Specification

## 1. Overview & Character Continuity
A strict rule of StoryVerse Tamil is **absolute character consistency across all episodes**. The visual appearance, anatomical proportions, clothing, and facial features of **Velu** and **Stella** must remain identical from episode to episode. They are permanent 3D digital assets stored as master `.blend` files in Google Drive.

Approved visual references:
- **Velu**: [velu_reference.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/media/character_references/velu_reference.jpg)
- **Stella**: [stella_reference.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/media/character_references/stella_reference.jpg)
- **Two-Shot Reference**: [velu_stella_tea_shop.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/media/character_references/velu_stella_tea_shop.jpg)

---

## 2. Character A: Velu (Traditional South Indian Man)

### 2.1 Visual Profile
- **Age**: 35–40 years old.
- **Ethnicity / Origin**: South Indian (Tamil Nadu village).
- **Physique**: Natural, lean-medium rural working build.
- **Head & Face**: Oval face, short black neatly groomed hair, expressive brown eyes with prominent eyebrows, mustache, warm dusky Indian skin tone (`#8D5524` to `#C68642`).
- **Attire**:
  - **Upper Body**: White cotton sleeveless inner banyan (or round-neck cotton undershirt) with ribbed fabric micro-texture.
  - **Lower Body**: Traditional South Indian checkered cotton lungi (blue, turquoise, and white grid pattern) tied at the waist with folded front drape.
  - **Footwear**: Rural leather slippers (chappals) or bare feet for village indoor/veranda shots.

### 2.2 Skeletal Armature Structure (`rig_velu`)
The armature follows a standard bipedal humanoid hierarchy with forward kinematics (FK) and inverse kinematics (IK) support:

```
Root
 └── Pelvis (Hips)
      ├── Spine_01 (Abdomen)
      │    └── Spine_02 (Chest)
      │         ├── Neck
      │         │    └── Head
      │         │         ├── Eye_L & Eye_R
      │         │         └── Jaw
      │         ├── Clavicle_L ── UpperArm_L ── Forearm_L ── Hand_L (Thumb, Index, Mid)
      │         └── Clavicle_R ── UpperArm_R ── Forearm_R ── Hand_R (Thumb, Index, Mid)
      ├── Thigh_L ── Shin_L ── Foot_L ── Toe_L
      └── Thigh_R ── Shin_R ── Foot_R ── Toe_R
```

### 2.3 Facial Shape Keys (Blendshapes)
To support natural speech and expressive acting, Velu's head mesh includes standard facial shape keys:
1. `Basis`: Neutral resting face.
2. `jaw_open`: Lower jaw drops down (for vowels `aa`, `ah`).
3. `mouth_smile`: Lip corners pull upward and outward (for happy/amused reactions).
4. `mouth_pucker`: Lips round into a circle (for `oo`, `oh`, whistling, doubt).
5. `mouth_wide`: Lips stretch horizontally (for `ee`, `eh`).
6. `mouth_closed_tight`: Lips compress (for consonants `m`, `b`, `p`).
7. `blink_L` & `blink_R`: Eyelid closure for organic blinking.
8. `brow_up`: Both eyebrows raise (for surprise, questioning).
9. `brow_doubt_L`: Left eyebrow raised high while right eyebrow lowers (Velu's signature quizzical look).

---

## 3. Character B: Stella (Living Golden Star Mascot)

### 3.1 Visual Profile
- **Identity**: Living celestial four-pointed golden-yellow star mascot with charming, friendly anthropomorphic features.
- **Surface & Material**: Stylized golden satin / warm amber shader (`#FFD700` base) with a gentle diffuse emission glow (`#FFF2A3` emission factor: 0.15) to create a subtle magical aura.
- **Face**:
  - Two large expressive, glossy cartoon eyes with dark pupils and white specular highlights.
  - Curved eyebrows that float with organic fluidity.
  - Soft rosy-pink cheek blush circles (`#FF9999` with soft alpha blend).
  - Clean animated mouth contour.
- **Attire**: Dark indigo-blue tailored pants (`#1A237E`) fitting the lower star points.

### 3.2 Skeletal Armature Structure (`rig_stella`)
Stella's rig is designed for expressive floating, spinning, and arm-like star-point gestures:

```
Root
 └── Star_Center (Body / Pelvis)
      ├── Point_Top (Head / Crest)
      ├── Point_Left (Left Arm / Tip)
      ├── Point_Right (Right Arm / Tip)
      ├── Point_Bottom_L (Left Leg in pants)
      ├── Point_Bottom_R (Right Leg in pants)
      ├── Eye_L & Eye_R
      └── Floating_Anchor (Driven by sinusoidal bobbing curve)
```

### 3.3 Facial Shape Keys (Blendshapes)
1. `Basis`: Friendly neutral smile.
2. `mouth_open`: Mouth opens into a happy oval.
3. `mouth_o`: Rounded small mouth for explaining or wonder.
4. `mouth_smile_wide`: Broad beaming smile showing pure delight.
5. `blink_both`: Playful simultaneous blink / wink.
6. `eye_sparkle`: Pupil scale expansion for magical moments.
7. `point_wiggle_L` & `point_wiggle_R`: Subtle bend deformers on the horizontal star points for gesturing.

---

## 4. Materials & Shaders (EEVEE & Cycles PBR)

### Velu Materials:
1. `M_Velu_Skin`: Principled BSDF with Subsurface Scattering (`Subsurface Weight: 0.12`, `Subsurface Radius: [1.0, 0.4, 0.2]`, `Roughness: 0.45`).
2. `M_Velu_Banyan`: White cotton fabric (`Base Color: #F4F4F6`, `Roughness: 0.85`, procedural fabric weave bump map).
3. `M_Velu_Lungi`: Checkered procedural / image texture mapping turquoise, navy blue, and white crisscross lines with anisotropic roughness.

### Stella Materials:
1. `M_Stella_Gold`: Principled BSDF (`Base Color: #FFCA28`, `Metallic: 0.25`, `Roughness: 0.20`, `Emission Color: #FFE082`, `Emission Strength: 0.35`).
2. `M_Stella_Pants`: Dark indigo denim (`Base Color: #1A237E`, `Roughness: 0.70`).
3. `M_Stella_Eyes`: High-gloss ceramic coat (`Roughness: 0.05`, `IOR: 1.45`).

---

## 5. Asset Preservation & Versioning Rules
1. Master asset files are saved as `velu_v1.0.blend` and `stella_v1.0.blend`.
2. Any modifications require branching to a new version increment (e.g. `v1.1`) without overwriting previous working versions.
3. Automated backup copies are mirrored to `assets/characters/` in the repository and Google Drive.
