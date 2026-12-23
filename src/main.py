    key, account, token = (os.environ[name].strip() for name in SECRETS)
    config = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))

    out = root / "out"
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)

    print(f"สินค้า: {product.name}\n1/4 หาข้อมูล")
    docs = find_sources(product, key, config["text_model"], config["trusted_domains"])
    print("2/4 เขียนบท")
    script = write_script(product, docs, key, config["text_model"])
    print("3/4 ทำเสียงและภาพ")
    images, audio = [], []
    for i, scene in enumerate(script.scenes):
        sound = work / f"{i}.wav"
        speak(scene.text, sound, key, config["tts_model"], config["voice"])
        audio.append(sound)
        if scene.image_prompt is None:
            # กระจายใช้รูปสินค้าหลายรูปวนไปตามลำดับฉาก
            product_image = product.images[i % len(product.images)]
            images.append(product_image)
        else:
            images.append(draw(scene.image_prompt, work / f"{i}.jpg",
                               account, token, config["image_model"]))
    print("4/4 ตัดต่อ")
    render(images, audio, [s.text for s in script.scenes], out / "clip.mp4")

    files = {
        "caption.txt": script.caption,
        "source.txt": "\n".join(f"{TIERS[d.tier]}: {d.url}" for d in docs),
        "link.txt": product.link,
        "script.txt": "\n".join(s.text for s in script.scenes),
    }
    for name, text in files.items():
        (out / name).write_text(text + "\n", encoding="utf-8")
    mark_used(queue, product.id)  # หลังทุกอย่างสำเร็จเท่านั้น
    return out


if __name__ == "__main__":
    run(Path.cwd())
