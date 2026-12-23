            raise QueueError(
                f"สินค้า {row.get('id', '?')} ต้องระบุชื่อไฟล์ใน image อย่างน้อย 1 รูป"
            )

        images = [
            path.parent / "images" / filename.strip()
            for filename in filenames
        ]

        if not row.get("used"):
            missing_images = [image.name for image in images if not image.is_file()]
            if missing_images:
                raise QueueError(
                    f"ไม่พบรูปสินค้า {', '.join(missing_images)} ใน queue/images"
                )

        items.append(Product(
            str(row["id"]),
            row["name"],
            row["topic"],
            row["link"],
            images,
            bool(row.get("used")),
            row.get("sources") or [],
        ))
    return items


def next_product(items: list[Product]) -> Product:
    for item in items:
        if not item.used:
            return item
    raise QueueError("ไม่มีสินค้าเหลือ กรุณาเติมคิวใน queue/products.yaml")


def mark_used(path: Path, product_id: str) -> None:
    rows = _read(path)
    for row in rows:
        if str(row["id"]) == product_id:
            row["used"] = True
    path.write_text(yaml.safe_dump(rows, allow_unicode=True, sort_keys=False), encoding="utf-8")
