import tomllib
from pathlib import Path

from test_city_images import EXPECTED_IMAGES

REPO = Path(__file__).parent.parent
REGISTRY = REPO / "images-licenses.toml"
WEB_DIR = REPO / "src" / "cidadolandia" / "web"
IMAGES_DIR = WEB_DIR / "img"

ALLOWED_LICENSES = {"MIT", "CC0-1.0"}
REQUIRED_FIELDS = ["file", "author", "source", "license"]
IMAGE_SUFFIXES = {".png", ".svg", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}


def registry_problems(registry_path, images_dir, web_dir):
    """Lista o que está errado entre o registro de licenças e as imagens do projeto."""
    if not registry_path.exists():
        return [f"{registry_path.name} não existe"]
    records = tomllib.loads(registry_path.read_text()).get("image", [])

    problems = []
    for position, record in enumerate(records, start=1):
        for field in REQUIRED_FIELDS:
            value = record.get(field)
            if not isinstance(value, str) or not value.strip():
                problems.append(f"registro {position}: campo {field} faltando ou vazio")
        license_id = record.get("license")
        if isinstance(license_id, str) and license_id and license_id not in ALLOWED_LICENSES:
            problems.append(f"registro {position}: licença não aceita: {license_id}")

    names = [record.get("file") for record in records]
    on_disk = sorted(path.name for path in images_dir.glob("*") if path.is_file())
    for name in on_disk:
        if names.count(name) == 0:
            problems.append(f"{name}: imagem sem registro")
        elif names.count(name) > 1:
            problems.append(f"{name}: registro repetido")
    for name in sorted({name for name in names if name} - set(on_disk)):
        problems.append(f"{name}: registro órfão, o arquivo não existe")

    for path in sorted(web_dir.rglob("*")):
        is_image = path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
        if is_image and images_dir not in path.parents:
            problems.append(f"{path.relative_to(web_dir)}: imagem fora de web/img")
    return problems


def make_project(tmp_path, registry_text, images=("a.png",)):
    web = tmp_path / "web"
    img = web / "img"
    img.mkdir(parents=True)
    for name in images:
        (img / name).write_bytes(b"png")
    registry = tmp_path / "images-licenses.toml"
    if registry_text is not None:
        registry.write_text(registry_text)
    return registry, img, web


def record(file="a.png", author="alguém", source="de algum lugar", license_id="CC0-1.0"):
    return (
        f'[[image]]\nfile = "{file}"\nauthor = "{author}"\n'
        f'source = "{source}"\nlicense = "{license_id}"\n\n'
    )


def test_the_repository_registry_matches_its_images():
    assert registry_problems(REGISTRY, IMAGES_DIR, WEB_DIR) == []


def test_a_consistent_registry_has_no_problems(tmp_path):
    registry, img, web = make_project(
        tmp_path, record("a.png") + record("b.png"), ["a.png", "b.png"]
    )

    assert registry_problems(registry, img, web) == []


def test_a_missing_registry_file_is_a_problem(tmp_path):
    registry, img, web = make_project(tmp_path, None)

    assert "não existe" in registry_problems(registry, img, web)[0]


def test_an_image_without_a_record_is_reported(tmp_path):
    registry, img, web = make_project(tmp_path, record("a.png"), ["a.png", "solta.png"])

    assert registry_problems(registry, img, web) == ["solta.png: imagem sem registro"]


def test_a_repeated_record_is_reported(tmp_path):
    registry, img, web = make_project(tmp_path, record("a.png") + record("a.png"))

    assert registry_problems(registry, img, web) == ["a.png: registro repetido"]


def test_a_record_without_a_file_is_reported(tmp_path):
    registry, img, web = make_project(tmp_path, record("a.png") + record("fantasma.png"))

    assert registry_problems(registry, img, web) == [
        "fantasma.png: registro órfão, o arquivo não existe"
    ]


def test_an_empty_or_missing_field_is_reported(tmp_path):
    registry, img, web = make_project(tmp_path, record(author="  "))
    missing_source = '[[image]]\nfile = "a.png"\nauthor = "x"\nlicense = "MIT"\n'
    registry_missing, img_missing, web_missing = make_project(tmp_path / "outro", missing_source)

    assert registry_problems(registry, img, web) == ["registro 1: campo author faltando ou vazio"]
    assert registry_problems(registry_missing, img_missing, web_missing) == [
        "registro 1: campo source faltando ou vazio"
    ]


def test_any_license_other_than_mit_or_cc0_is_reported(tmp_path):
    registry, img, web = make_project(tmp_path, record(license_id="CC-BY-4.0"))

    assert registry_problems(registry, img, web) == ["registro 1: licença não aceita: CC-BY-4.0"]


def test_an_image_outside_web_img_is_reported(tmp_path):
    registry, img, web = make_project(tmp_path, record("a.png"))
    (web / "logo.svg").write_text("<svg/>")
    (web / "outra").mkdir()
    (web / "outra" / "foto.JPG").write_bytes(b"jpg")

    assert registry_problems(registry, img, web) == [
        "logo.svg: imagem fora de web/img",
        "outra/foto.JPG: imagem fora de web/img",
    ]


def test_the_repository_registry_lists_exactly_the_expected_images_under_cc0():
    records = tomllib.loads(REGISTRY.read_text())["image"]

    assert sorted(record["file"] for record in records) == sorted(EXPECTED_IMAGES)
    # a arte é CC0 por decisão do mantenedor (research.md, item 7): trocar exige mudar este teste
    assert {record["license"] for record in records} == {"CC0-1.0"}
