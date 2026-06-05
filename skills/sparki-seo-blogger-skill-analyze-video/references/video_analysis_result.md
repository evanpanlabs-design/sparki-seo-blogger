# VideoAnalysisResult Reference

Full output schema from Gemini multimodal video analysis.

## Top-Level Fields

| Field | Type | Description |
|-------|------|-------------|
| `hook_opening` | `HookOpening` | Opening frame and hook analysis |
| `story_line` | `StoryLine` | Narrative structure and stages |
| `recommended_frames` | `RecommendedFrames` | Frame extraction with timestamps and quality |
| `emotional_engagement` | `EmotionalEngagement` | Emotional beats and triggers |
| `content_distinction` | `ContentDistinction` | Unique elements and copyable insights |
| `technical_details` | `TechnicalDetails` | BGM, transitions, lighting |

---

## HookOpening

| Field | Type | Description |
|-------|------|-------------|
| `first_frame_description` | `str` | Precise description: who/what/where/emotion/lighting/text |
| `hook_text_exact` | `str` | Exact text overlay transcription |
| `hook_technique` | `str` | Specific technique description |
| `time_to_main_content` | `int` | Seconds until core content begins |
| `relatability_element` | `str` | How it makes viewers think "this is so me" |

---

## StoryLine

| Field | Type | Description |
|-------|------|-------------|
| `narrative_summary` | `str` | 3-5 sentences as narrative (not categories) |
| `stages` | `list[Stage]` | Video stages breakdown |
| `ending_payoff` | `str` | How video ends, CTA, twist, emotional landing |

### Stage

| Field | Type | Description |
|-------|------|-------------|
| `time_range` | `str` | e.g., "0-8s" |
| `what_happens` | `str` | Specific actions, scenes, character states |
| `visual_elements` | `list[str]` | Specific items visible |
| `audio_context` | `str` | Music mood, dialogue, sound effects |
| `editing_technique` | `str` | Quick cuts, slow-mo, jump cuts, etc. |
| `unique_detail` | `str` | Most distinctive, worth-remembering detail |

---

## RecommendedFrames

| Field | Type | Description |
|-------|------|-------------|
| `description` | `str` | Description of frame extraction |
| `quality_criteria` | `object` | Quality evaluation criteria |
| `frames` | `list[Frame]` | 10-15 extracted frames |
| `scene_breakdown` | `SceneBreakdown` | Key moments summary |
| `cover_image_timestamps` | `CoverImageTimestamps` | Timestamps for horizontal stitched cover |

### Frame

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | `float` | Time code in seconds, must be >= 0 and <= video duration |
| `frame_type` | `str` | `HIGHLY_RECOMMENDED` \| `RECOMMENDED` \| `FALLBACK` |
| `frame_type_reason` | `str` | One sentence explaining frame type |
| `visual_quality` | `VisualQuality` | Quality assessment object |
| `reason` | `str` | Detailed explanation of why selected |
| `suitable_for` | `str` | `THUMBNAIL` \| `BLOG_ILLUSTRATION` \| `SOCIAL_MEDIA` \| `ALL_PURPOSES` |

### VisualQuality

| Field | Type | Description |
|-------|------|-------------|
| `subject_size` | `str` | `LARGE` \| `MEDIUM` \| `SMALL` |
| `clarity` | `str` | `SHARP` \| `ACCEPTABLE` \| `BLURRY` |
| `brightness` | `str` | `WELL_LIT` \| `ACCEPTABLE` \| `TOO_DARK` \| `TOO_BRIGHT` |
| `colors` | `str` | `VIBRANT` \| `ACCEPTABLE` \| `DULL` |
| `has_text_overlay` | `bool` | Whether text is overlaid |
| `text_blocks_subject` | `bool` | Whether text blocks the subject |
| `composition_score` | `int` | 1-5 scale (5=excellent) |

### SceneBreakdown

| Field | Type | Description |
|-------|------|-------------|
| `opening_hook` | `str` | Best frame from 0-5s with strong hook |
| `peak_moments` | `list[str]` | Top 3 visually striking timestamps |
| `closing_payoff` | `str` | Best frame from final 10s |
| `tutorial_key_moments` | `list[str]` | Best frames showing technique/action |

### CoverImageTimestamps

| Field | Type | Description |
|-------|------|-------------|
| `description` | `str` | Description of cover image selection |
| `selection_criteria` | `object` | Selection criteria object |
| `timestamps` | `list[TimestampEntry]` | 4-5 timestamps for stitched cover |

### TimestampEntry

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | `float` | Time in seconds, must be >= 0 and <= duration |
| `reason` | `str` | Why this moment works for horizontal cover |

---

## EmotionalEngagement

| Field | Type | Description |
|-------|------|-------------|
| `emotional_beat` | `str` | Specific emotion triggered with moment reference |
| `relatability_moment` | `str` | Moment that makes viewers think "this is exactly like me" |
| `motivation_trigger` | `str` | Impulse viewers get (want to try/share/comment) |

---

## ContentDistinction

| Field | Type | Description |
|-------|------|-------------|
| `unique_element` | `str` | Single most unique element |
| `copyable_insight` | `str` | One thing other creators should replicate (specific + actionable) |

---

## TechnicalDetails

| Field | Type | Description |
|-------|------|-------------|
| `bgm_why` | `str` | Why music fits the video (emotion/tempo/cultural reference) |
| `transition_style` | `str` | Overall editing style |
| `lighting_mood` | `str` | Lighting style and mood it creates |