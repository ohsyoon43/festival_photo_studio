"""CR2/JPG/PNG -> 전시용 JPG(긴 변 2560px)와 썸네일"""
import io
import rawpy
from PIL import Image, ImageOps


def _open_cr2(data):
    with rawpy.imread(io.BytesIO(data)) as raw:
        try:  # 카메라가 CR2 안에 넣어 둔 JPG (색감이 카메라 그대로)
            t = raw.extract_thumb()
            if t.format == rawpy.ThumbFormat.JPEG:
                img = Image.open(io.BytesIO(t.data))
                if max(img.size) >= 2000:
                    if img.getexif().get(274, 1) != 1:
                        return ImageOps.exif_transpose(img)
                    angle = {3: 180, 5: 90, 6: 270}.get(raw.sizes.flip)
                    return img.rotate(angle, expand=True) if angle else img
        except (rawpy.LibRawNoThumbnailError, rawpy.LibRawUnsupportedThumbnailError):
            pass
        return Image.fromarray(raw.postprocess(use_camera_wb=True))


def _jpg(img, side, quality):
    copy = img.copy()
    copy.thumbnail((side, side), Image.LANCZOS)
    out = io.BytesIO()
    copy.save(out, "JPEG", quality=quality, icc_profile=img.info.get("icc_profile"))
    return out.getvalue()


def convert(name, data):
    if name.lower().endswith(".cr2"):
        img = _open_cr2(data)
    else:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, "white")
        bg.paste(img, mask=img.getchannel("A"))
        img = bg
    img = img.convert("RGB") if img.mode != "RGB" else img
    return _jpg(img, 2560, 90), _jpg(img, 400, 80), img.height > img.width
