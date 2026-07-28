import pytest
from app.services.marc import MARCProcessor, MARCValidationError


def test_parse_simple_record():
    lines = [
        "100 1  $a García Márquez, Gabriel",
        "245 1 0$a Cien años de soledad",
        "264  1 $a Madrid $b Alfaguara $c 2007",
        "300    $a 496 p. ; $c 22 cm",
        "650  4 $a Literatura latinoamericana",
    ]
    record = MARCProcessor.parse_from_string_list(lines)
    assert len(record.fields) == 5

    field_245 = record.get_field("245")
    assert field_245 is not None
    assert field_245.tag == "245"
    assert field_245.ind1 == "1"
    assert field_245.ind2 == "0"

    titulo = field_245.get_subfield("a")
    assert titulo == "Cien años de soledad"


def test_validate_missing_245():
    lines = [
        "100 1  $a Cervantes, Miguel de",
        "264  1 $a Madrid $b Imprenta Real $c 1605",
    ]
    record = MARCProcessor.parse_from_string_list(lines)

    with pytest.raises(MARCValidationError) as exc_info:
        MARCProcessor.validate(record)

    assert "245" in str(exc_info.value)


def test_validate_missing_245a():
    lines = ["245 1 0$b Subtítulo sin título"]
    record = MARCProcessor.parse_from_string_list(lines)

    with pytest.raises(MARCValidationError) as exc_info:
        MARCProcessor.validate(record)

    assert "245$a" in str(exc_info.value)


def test_validate_valid_record():
    lines = ["100 1  $a García Márquez, Gabriel", "245 1 0$a Cien años de soledad"]
    record = MARCProcessor.parse_from_string_list(lines)
    assert MARCProcessor.validate(record) == True


def test_serialize_clean():
    lines = [
        "020    $a 9788420471839",
        "100 1  $a García Márquez, Gabriel",
        "245 1 0$a Cien años de soledad",
        "264  1 $a Madrid $b Alfaguara $c 2007",
        "300    $a 496 p. ; $c 22 cm",
        "650  4 $a Literatura latinoamericana",
    ]
    record = MARCProcessor.parse_from_string_list(lines)
    clean = MARCProcessor.serialize_clean(record)

    assert clean["isbn"] == "9788420471839"
    assert clean["autor"] == "García Márquez, Gabriel"
    assert clean["titulo"] == "Cien años de soledad"
    assert "Madrid" in clean["publicacion"]
    assert "Alfaguara" in clean["publicacion"]
    assert "2007" in clean["publicacion"]
    assert "496 p." in clean["descripcion_fisica"]
    assert "Literatura latinoamericana" in clean["materias"]


def test_isbn10_validation():
    assert MARCProcessor._validate_isbn10("8420471839") == True

    with pytest.raises(MARCValidationError):
        MARCProcessor._validate_isbn10("1234567890")


def test_isbn13_validation():
    assert MARCProcessor._validate_isbn13("9788420471839") == True

    with pytest.raises(MARCValidationError):
        MARCProcessor._validate_isbn13("9781234567890")


def test_invalid_isbn_length():
    with pytest.raises(MARCValidationError) as exc_info:
        MARCProcessor.validate_isbn("12345")

    assert "10 o 13 dígitos" in str(exc_info.value)


def test_control_field():
    lines = ["001 12345", "245 1 0$a Test"]
    record = MARCProcessor.parse_from_string_list(lines)

    field_001 = record.get_field("001")
    assert field_001 is not None
    assert field_001.value == "12345"


def test_multiple_subfields():
    lines = ["245 1 0$a Título principal $b Subtítulo $c por Autor"]
    record = MARCProcessor.parse_from_string_list(lines)
    field = record.get_field("245")

    assert field.get_subfield("a") == "Título principal"
    assert field.get_subfield("b") == "Subtítulo"
    assert field.get_subfield("c") == "por Autor"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
