from pydantic import BaseModel, field_validator
from typing import List, Optional


class MARCSubfield(BaseModel):
    code: str
    value: str


class MARCDataField(BaseModel):
    tag: str
    ind1: str = " "
    ind2: str = " "
    subfields: List[MARCSubfield] = []

    def get_subfield(self, code: str) -> Optional[str]:
        for sf in self.subfields:
            if sf.code == code:
                return sf.value
        return None


class MARCControlField(BaseModel):
    tag: str
    value: str


class MARCRecord(BaseModel):
    fields: List[MARCDataField | MARCControlField] = []

    def get_field(self, tag: str):
        for f in self.fields:
            if f.tag == tag:
                return f
        return None

    def get_fields(self, tag: str):
        return [f for f in self.fields if f.tag == tag]


class MARCValidationError(Exception):
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


class MARCProcessor:
    @staticmethod
    def parse_from_string_list(lines: List[str]) -> MARCRecord:
        record = MARCRecord()

        for line in lines:
            line = line.strip()
            if not line:
                continue

            tag = line[:3]
            if not tag.isdigit():
                continue

            if int(tag) <= 9:
                value = line[3:].strip()
                record.fields.append(MARCControlField(tag=tag, value=value))
            else:
                indicators = line[3:5] if len(line) > 4 else "  "
                ind1 = indicators[0] if len(indicators) > 0 else " "
                ind2 = indicators[1] if len(indicators) > 1 else " "

                rest = line[5:] if len(line) > 5 else ""
                subfields = []

                parts = rest.split("$")
                for part in parts:
                    if len(part) >= 2:
                        code = part[0]
                        value = part[1:].strip()
                        subfields.append(MARCSubfield(code=code, value=value))

                record.fields.append(
                    MARCDataField(
                        tag=tag,
                        ind1=ind1,
                        ind2=ind2,
                        subfields=subfields,
                    )
                )

        return record

    @staticmethod
    def validate(record: MARCRecord) -> bool:
        field_245 = record.get_field("245")
        if not field_245:
            raise MARCValidationError("Campo 245 (Título) es obligatorio", field="245")

        if isinstance(field_245, MARCDataField):
            titulo = field_245.get_subfield("a")
            if not titulo or not titulo.strip():
                raise MARCValidationError(
                    "Subcampo 245$a (Título) es obligatorio", field="245$a"
                )
        else:
            raise MARCValidationError(
                "Campo 245 debe ser un campo de datos con indicadores", field="245"
            )

        for field in record.fields:
            if isinstance(field, MARCDataField) and int(field.tag) > 9:
                if len(field.ind1) != 1:
                    raise MARCValidationError(
                        f"Indicador 1 del campo {field.tag} debe tener exactamente 1 carácter",
                        field=field.tag,
                    )
                if len(field.ind2) != 1:
                    raise MARCValidationError(
                        f"Indicador 2 del campo {field.tag} debe tener exactamente 1 carácter",
                        field=field.tag,
                    )

        field_020 = record.get_field("020")
        if field_020 and isinstance(field_020, MARCDataField):
            isbn = field_020.get_subfield("a")
            if isbn:
                MARCProcessor.validate_isbn(isbn)

        return True

    @staticmethod
    def validate_isbn(isbn: str) -> bool:
        isbn_clean = isbn.replace("-", "").replace(" ", "")

        if len(isbn_clean) == 10:
            return MARCProcessor._validate_isbn10(isbn_clean)
        elif len(isbn_clean) == 13:
            return MARCProcessor._validate_isbn13(isbn_clean)
        else:
            raise MARCValidationError(
                f"ISBN debe tener 10 o 13 dígitos, tiene {len(isbn_clean)}",
                field="020$a",
            )

    @staticmethod
    def _validate_isbn10(isbn: str) -> bool:
        if not isbn[:-1].isdigit():
            raise MARCValidationError(
                "ISBN-10 contiene caracteres inválidos", field="020$a"
            )

        total = 0
        for i in range(9):
            total += int(isbn[i]) * (10 - i)

        check = isbn[9].upper()
        if check == "X":
            total += 10
        elif check.isdigit():
            total += int(check)
        else:
            raise MARCValidationError(
                "Dígito de control ISBN-10 inválido", field="020$a"
            )

        if total % 11 != 0:
            raise MARCValidationError(
                "ISBN-10 inválido (dígito de control incorrecto)", field="020$a"
            )

        return True

    @staticmethod
    def _validate_isbn13(isbn: str) -> bool:
        if not isbn.isdigit():
            raise MARCValidationError(
                "ISBN-13 contiene caracteres inválidos", field="020$a"
            )

        total = 0
        for i in range(12):
            multiplier = 1 if i % 2 == 0 else 3
            total += int(isbn[i]) * multiplier

        check_digit = (10 - (total % 10)) % 10

        if check_digit != int(isbn[12]):
            raise MARCValidationError(
                "ISBN-13 inválido (dígito de control incorrecto)", field="020$a"
            )

        return True

    @staticmethod
    def serialize_clean(record: MARCRecord) -> dict:
        result = {}

        field_020 = record.get_field("020")
        if field_020 and isinstance(field_020, MARCDataField):
            isbn = field_020.get_subfield("a")
            if isbn:
                result["isbn"] = isbn.replace("-", "")

        field_100 = record.get_field("100")
        if field_100 and isinstance(field_100, MARCDataField):
            autor = field_100.get_subfield("a")
            if autor:
                result["autor"] = autor.strip()

        field_245 = record.get_field("245")
        if field_245 and isinstance(field_245, MARCDataField):
            titulo = field_245.get_subfield("a")
            if titulo:
                result["titulo"] = titulo.strip()
            subtitulo = field_245.get_subfield("b")
            if subtitulo:
                result["subtitulo"] = subtitulo.strip()

        field_250 = record.get_field("250")
        if field_250 and isinstance(field_250, MARCDataField):
            edicion = field_250.get_subfield("a")
            if edicion:
                result["edicion"] = edicion.strip()

        field_264 = record.get_field("264")
        if field_264 and isinstance(field_264, MARCDataField):
            partes = []
            lugar = field_264.get_subfield("a")
            if lugar:
                partes.append(lugar.strip())
            editorial = field_264.get_subfield("b")
            if editorial:
                partes.append(editorial.strip())
            año = field_264.get_subfield("c")
            if año:
                partes.append(año.strip())
            if partes:
                result["publicacion"] = (
                    " : ".join(partes[:2]) if len(partes) >= 2 else partes[0]
                )
                if len(partes) >= 3:
                    result["publicacion"] += f", {partes[2]}"

        field_300 = record.get_field("300")
        if field_300 and isinstance(field_300, MARCDataField):
            partes = []
            paginas = field_300.get_subfield("a")
            if paginas:
                partes.append(paginas.strip())
            dimensiones = field_300.get_subfield("c")
            if dimensiones:
                partes.append(dimensiones.strip())
            if partes:
                result["descripcion_fisica"] = " ; ".join(partes)

        field_650s = record.get_fields("650")
        if field_650s:
            materias = []
            for field in field_650s:
                if isinstance(field, MARCDataField):
                    materia = field.get_subfield("a")
                    if materia:
                        materias.append(materia.strip())
            if materias:
                result["materias"] = materias

        return result
