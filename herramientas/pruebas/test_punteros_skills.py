"""Pruebas de los punteros de las skills, sin red.

Uso:
    python3 -I -B -m unittest discover -s herramientas/pruebas

El texto completo de cada skill vive en .claude/skills/<nombre>/SKILL.md, que solo carga Claude Code.
Otros agentes (Antigravity, Gemini CLI) leen .agents/skills/, donde cada skill tiene un puntero con el
mismo name y la misma description, que remite a la skill completa. A diferencia de las demás pruebas,
esta no llama a un script: lee la estructura del repo, para que las dos ubicaciones no se
desincronicen en silencio.

También comprueba que cada sección de un módulo que nombra una skill, como `06/CAT-BOLSAS`, exista en ese
módulo, y que el índice de /bolsas (.claude/skills/bolsas/SKILL.md) nombre cada archivo de pedido de su carpeta y
ninguno que falte, como test_pasos_configurar.py hace con /configurar.
"""
import pathlib
import re
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
COMPLETAS = RAIZ / ".claude" / "skills"
PUNTEROS = RAIZ / ".agents" / "skills"


def skills(carpeta):
    """Nombres de las carpetas de carpeta que tienen un SKILL.md."""
    return sorted(d.name for d in carpeta.iterdir() if (d / "SKILL.md").is_file()) if carpeta.is_dir() else []


def leer_skill(archivo):
    """Frontmatter (como diccionario de líneas «clave: valor») y cuerpo de un SKILL.md."""
    texto = archivo.read_text(encoding="utf-8").replace("\r\n", "\n")
    _, frontmatter, cuerpo = texto.split("---\n", 2)
    campos = dict(linea.split(": ", 1) for linea in frontmatter.splitlines() if ": " in linea)
    return campos, cuerpo


class PunterosDeSkills(unittest.TestCase):
    def test_hay_skills_completas(self):
        self.assertTrue(skills(COMPLETAS))

    def test_cada_skill_completa_tiene_su_puntero(self):
        faltan = sorted(set(skills(COMPLETAS)) - set(skills(PUNTEROS)))
        self.assertEqual(faltan, [], "skills de .claude/skills/ sin puntero en .agents/skills/")

    def test_no_hay_punteros_sin_skill_completa(self):
        sobran = sorted(set(skills(PUNTEROS)) - set(skills(COMPLETAS)))
        self.assertEqual(sobran, [], "punteros de .agents/skills/ sin skill en .claude/skills/")

    def test_name_y_description_coinciden(self):
        for nombre in sorted(set(skills(COMPLETAS)) & set(skills(PUNTEROS))):
            with self.subTest(skill=nombre):
                completa, _ = leer_skill(COMPLETAS / nombre / "SKILL.md")
                puntero, _ = leer_skill(PUNTEROS / nombre / "SKILL.md")
                for campo in ("name", "description"):
                    self.assertIn(campo, completa)
                    self.assertEqual(puntero.get(campo), completa[campo], f"{campo} distinto")

    def test_el_puntero_cita_la_ruta_de_la_skill_completa(self):
        for nombre in skills(PUNTEROS):
            with self.subTest(skill=nombre):
                _, cuerpo = leer_skill(PUNTEROS / nombre / "SKILL.md")
                self.assertIn(f".claude/skills/{nombre}/SKILL.md", cuerpo)


# Una sección de un módulo como la nombran las skills: «06/CAT-BOLSAS», número del módulo y su ID.
SECCION = re.compile(r"\b(0[0-9]|1[01])/([A-Z]+(?:-[A-Z0-9]+)+)")


def secciones_nombradas():
    """{(número de módulo, ID de sección): [archivos de skill que la nombran]}, en todas las skills completas."""
    nombradas = {}
    for archivo in sorted(COMPLETAS.rglob("*.md")):
        for m in SECCION.finditer(archivo.read_text(encoding="utf-8")):
            nombradas.setdefault(m.groups(), []).append(str(archivo.relative_to(RAIZ)))
    return nombradas


def secciones_del_modulo(numero):
    """IDs de las secciones del módulo con ese número, o None si no hay módulo. Una sección es «## ID — Título» o, sin
    título, «## ID», como 05/HAB-FUENTES."""
    modulos = sorted(RAIZ.glob(f"{numero}_*.md"))
    if len(modulos) != 1:
        return None
    return set(re.findall(r"^## ([A-Z]+(?:-[A-Z0-9]+)+)(?: — |$)", modulos[0].read_text(encoding="utf-8"), re.M))


class SeccionesQueNombranLasSkills(unittest.TestCase):
    def test_hay_secciones_nombradas_en_bolsas(self):
        archivos = {a for lista in secciones_nombradas().values() for a in lista}
        self.assertTrue(any(a.startswith(".claude/skills/bolsas/") for a in archivos))

    def test_cada_seccion_nombrada_existe_en_su_modulo(self):
        for (numero, seccion), archivos in sorted(secciones_nombradas().items()):
            with self.subTest(seccion=f"{numero}/{seccion}"):
                secciones = secciones_del_modulo(numero)
                self.assertIsNotNone(secciones, f"no hay un solo módulo {numero}_*.md")
                self.assertIn(seccion, secciones, f"la nombran {sorted(set(archivos))}")


BOLSAS = COMPLETAS / "bolsas"
PEDIDO = re.compile(r"`([a-z0-9-]+\.md)`")


class PedidosDeBolsas(unittest.TestCase):
    """El índice de /bolsas nombra el archivo de cada pedido, que vive junto a él."""

    def nombrados(self):
        return set(PEDIDO.findall((BOLSAS / "SKILL.md").read_text(encoding="utf-8")))

    def archivos(self):
        return {a.name for a in BOLSAS.glob("*.md") if a.name != "SKILL.md"}

    def test_el_indice_nombra_sus_cinco_pedidos(self):
        pedidos = {"alta.md", "reinvestigar.md", "retirar.md", "buscar.md", "explorar.md"}
        self.assertLessEqual(pedidos, self.nombrados())

    def test_cada_pedido_nombrado_tiene_su_archivo(self):
        self.assertEqual(sorted(self.nombrados() - self.archivos()), [], "pedidos sin su archivo")

    def test_ningun_archivo_de_pedido_queda_sin_nombrar(self):
        self.assertEqual(sorted(self.archivos() - self.nombrados()), [], "archivos que el índice no nombra")

    def test_cada_pedido_abre_con_su_titulo(self):
        for nombre in sorted(self.archivos()):
            with self.subTest(archivo=nombre):
                primera = (BOLSAS / nombre).read_text(encoding="utf-8").splitlines()[0]
                self.assertTrue(primera.startswith("# "), primera)


if __name__ == "__main__":
    unittest.main()
