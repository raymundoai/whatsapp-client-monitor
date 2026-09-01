import importlib.util
import unittest
from pathlib import Path


BASE = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("publicar", BASE / "publicar.py")
PUBLICAR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PUBLICAR)


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.workflow = PUBLICAR.montar_workflow()
        self.names = {node["name"] for node in self.workflow["nodes"]}

    def test_ids_and_names_are_unique(self):
        ids = [node["id"] for node in self.workflow["nodes"]]
        names = [node["name"] for node in self.workflow["nodes"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(names), len(set(names)))

    def test_lid_path_is_not_active(self):
        self.assertNotIn("Tem @lid?", self.names)
        self.assertNotIn("Resolver Identidade (@lid)", self.names)
        self.assertNotIn("Merge identidade", self.names)
        self.assertEqual(
            self.workflow["connections"]["É mensagem de contato?"]["main"][0][0]["node"],
            "Normaliza telefone",
        )

    def test_all_connection_targets_exist(self):
        for outputs in self.workflow["connections"].values():
            for branch in outputs.get("main", []):
                for connection in branch:
                    self.assertIn(connection["node"], self.names)

    def test_client_metadata_is_versioned(self):
        code = (BASE / "js" / "casar-cliente.js").read_text(encoding="utf-8")
        for field in (
            "cliente_id", "email", "emails_adicionais", "projeto", "diretorio_projeto"
        ):
            self.assertIn(field, code)


if __name__ == "__main__":
    unittest.main()
