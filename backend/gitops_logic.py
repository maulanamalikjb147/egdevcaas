import os
import shutil
import string
import secrets
import logging
import re
from jinja2 import Environment, FileSystemLoader
from git import Repo
from ruamel.yaml import YAML
from dotenv import load_dotenv

# Load .env dari FOLDER INI (backend/.env)
load_dotenv() 

logger = logging.getLogger(__name__)

class GitOpsManager:
    def __init__(self):
        # --- DEFINISIKAN PATH INI DULU ---
        self.BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        self.TEMPLATES_ROOT_DIR = os.path.join(self.BASE_DIR, "templates")

        # --- BARU AMBIL KONFIGURASI LAIN ---
        self.GIT_REPO_URL = os.getenv("GIT_REPO_URL")
        self.GIT_USERNAME = os.getenv("GIT_USERNAME")
        self.GIT_TOKEN = os.getenv("GIT_TOKEN")
        # self.GIT_BRANCH = os.getenv("GIT_BRANCH") # <-- HAPUS BARIS INI
        self.GIT_REPO_PATH = "/tmp/gitops_repo"

        # Modifikasi: Hapus self.GIT_BRANCH dari cek
        if not all([self.GIT_REPO_URL, self.GIT_USERNAME, self.GIT_TOKEN]):
            raise EnvironmentError("Git credentials (URL, Username, Token) not set in backend/.env")

        # --- BARU GUNAKAN self.TEMPLATES_ROOT_DIR DI SINI ---
        self.template_env = Environment(loader=FileSystemLoader(self.TEMPLATES_ROOT_DIR), trim_blocks=True, lstrip_blocks=True)
        self.yaml_parser = YAML()
        self.yaml_parser.preserve_quotes = True

        self.SERVICE_TYPE = "wordpress"
        self.CLIENT_MANIFESTS_PATH = f"manifests/{self.SERVICE_TYPE}"
        self.MAIN_KUSTOMIZATION_PATH = f"apps/{self.SERVICE_TYPE}/kustomization.yaml"
        self.TEMPLATE_DIR = self.SERVICE_TYPE

    def _get_resources(self, package: str):
        if package == "small":
            return {"cpu_request": "100m", "cpu_limit": "250m", "memory": "256Mi", "storage": "2Gi"}
        if package == "medium":
            return {"cpu_request": "250m", "cpu_limit": "500m", "memory": "512Mi", "storage": "5Gi"}
        if package == "large":
            return {"cpu_request": "500m", "cpu_limit": "1", "memory": "1Gi", "storage": "10Gi"}
        raise ValueError("Package not valid")

    def _generate_password(self, length=16):
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for i in range(length))
    
    def _slugify_domain(self, domain: str):
        """Mengubah 'blog-saya.com' menjadi 'blog-saya-com' agar valid sbg nama resource K8s."""
        slug = re.sub(r'[^a-z0-9-]', '-', domain.lower()).strip('-')
        if not slug:
            raise ValueError("Invalid domain produces empty slug")
        return slug

    def _clone_repo(self, branch: str): # <-- Tambah 'branch'
        repo_host_path = self.GIT_REPO_URL.split('//')[1]
        authenticated_url = f"https://{self.GIT_USERNAME}:{self.GIT_TOKEN}@{repo_host_path}"
        if os.path.exists(self.GIT_REPO_PATH):
            shutil.rmtree(self.GIT_REPO_PATH)
        logger.info(f"Cloning repo (branch: {branch})...")
        repo = Repo.clone_from(authenticated_url, self.GIT_REPO_PATH, branch=branch) # <-- Gunakan 'branch'
        with repo.config_writer() as cw:
            cw.set_value("user", "name", self.GIT_USERNAME)
            cw.set_value("user", "email", f"{self.GIT_USERNAME}@gitlab.com")
        return repo

    def _commit_and_push(self, repo: Repo, branch: str, message: str): # <-- Tambah 'branch'
        repo.git.add(A=True)
        repo.index.commit(message)
        logger.info(f"Pushing to origin (branch: {branch})...")
        repo.remotes.origin.push(branch) # <-- Gunakan 'branch'
        logger.info("Push successful.")

    def _render_and_write(self, template_name: str, context: dict, output_path: str):
        template = self.template_env.get_template(f"{self.TEMPLATE_DIR}/{template_name}")
        content = template.render(context)
        with open(output_path, "w") as f:
            f.write(content)

    def create_service(self, domain: str, package: str, branch: str): # <-- Tambah 'branch'
        repo = None
        domain_slug = self._slugify_domain(domain)
        repo_client_path = os.path.join(self.GIT_REPO_PATH, self.CLIENT_MANIFESTS_PATH, domain_slug)
        
        db_password = self._generate_password() # Buat password
        db_username = "root" # Sesuai template Anda

        try:
            repo = self._clone_repo(branch) # <-- Oper 'branch'
            if os.path.exists(repo_client_path):
                raise FileExistsError(f"Directory for {domain_slug} already exists in Git")
            
            os.makedirs(repo_client_path)
            
            render_context = {
                "domain": domain,
                "domain_slug": domain_slug,
                "db_password": db_password, 
                "db_username": db_username, 
                **self._get_resources(package)
            }
            
            template_folder_path = os.path.join(self.TEMPLATES_ROOT_DIR, self.TEMPLATE_DIR)
            templates_to_render = [f for f in os.listdir(template_folder_path) if f.endswith('.j2')]
            
            for template_name in templates_to_render:
                output_name = template_name.replace('.j2', '.yaml')
                output_path = os.path.join(repo_client_path, output_name)
                self._render_and_write(template_name, render_context, output_path)
            
            logger.info(f"Rendered all YAMLs for {domain}")

            main_kustomization_file = os.path.join(self.GIT_REPO_PATH, self.MAIN_KUSTOMIZATION_PATH)
            with open(main_kustomization_file, 'r') as f:
                kustomization_data = self.yaml_parser.load(f)

            new_resource_path = f"../../{self.CLIENT_MANIFESTS_PATH}/{domain_slug}"
            if 'resources' not in kustomization_data or kustomization_data['resources'] is None:
                kustomization_data['resources'] = []
            if new_resource_path not in kustomization_data['resources']:
                kustomization_data['resources'].append(new_resource_path)
            
            with open(main_kustomization_file, 'w') as f:
                self.yaml_parser.dump(kustomization_data, f)
            
            commit_message = f"Provision new WordPress: {domain} (Package: {package})"
            self._commit_and_push(repo, branch, commit_message) # <-- Oper 'branch'

            # Kembalikan password agar bisa disimpan di DB
            return db_username, db_password 

        finally:
            if os.path.exists(self.GIT_REPO_PATH):
                shutil.rmtree(self.GIT_REPO_PATH)

    def update_service_package(self, domain: str, new_package: str, branch: str): # <-- Tambah 'branch'
        """Update HANYA package (CPU/Memory)."""
        repo = None
        domain_slug = self._slugify_domain(domain)
        repo_client_path = os.path.join(self.GIT_REPO_PATH, self.CLIENT_MANIFESTS_PATH, domain_slug)

        try:
            new_resources = self._get_resources(new_package)
            new_resources.pop('storage', None) # Jangan update storage

            repo = self._clone_repo(branch) # <-- Oper 'branch'
            if not os.path.exists(repo_client_path):
                raise FileNotFoundError(f"Directory for {domain_slug} not found in Git")
            
            files_to_update = {
                "04-mysql-deployment.j2": "04-mysql-deployment.yaml",
                "07-wordpress-deployment.j2": "07-wordpress-deployment.yaml"
            }
            
            for template_name, output_name in files_to_update.items():
                output_path = os.path.join(repo_client_path, output_name)
                if os.path.exists(output_path):
                    render_context = {
                        "domain": domain,
                        "domain_slug": domain_slug,
                        **new_resources
                    }
                    self._render_and_write(template_name, render_context, output_path)
                else:
                    logger.warning(f"File {output_name} not found, skipping.")

            logger.info(f"Re-rendered deployment YAMLs for {domain} with new resources.")

            commit_message = f"Update resources for {domain} to package: {new_package}"
            self._commit_and_push(repo, branch, commit_message) # <-- Oper 'branch'

        finally:
            if os.path.exists(self.GIT_REPO_PATH):
                shutil.rmtree(self.GIT_REPO_PATH)


    def delete_service(self, domain: str, branch: str): # <-- Tambah 'branch'
        """Hapus service dari Git."""
        repo = None
        domain_slug = self._slugify_domain(domain)
        repo_client_path = os.path.join(self.GIT_REPO_PATH, self.CLIENT_MANIFESTS_PATH, domain_slug)

        try:
            repo = self._clone_repo(branch) # <-- Oper 'branch'
            if not os.path.exists(repo_client_path):
                logger.warning(f"Folder {domain_slug} not found in Git. Skipping Git delete.")
                return # Anggap sudah terhapus

            # 1. Hapus folder service
            shutil.rmtree(repo_client_path)
            logger.info(f"Deleted folder: {repo_client_path}")

            # 2. Edit Kustomization utama untuk hapus referensi
            main_kustomization_file = os.path.join(self.GIT_REPO_PATH, self.MAIN_KUSTOMIZATION_PATH)
            resource_path_to_remove = f"../../{self.CLIENT_MANIFESTS_PATH}/{domain_slug}"
            
            with open(main_kustomization_file, 'r') as f:
                kustomization_data = self.yaml_parser.load(f)

            if 'resources' in kustomization_data and kustomization_data['resources']:
                kustomization_data['resources'] = [
                    res for res in kustomization_data['resources'] 
                    if res != resource_path_to_remove
                ]
            
            with open(main_kustomization_file, 'w') as f:
                self.yaml_parser.dump(kustomization_data, f)
            logger.info(f"Removed '{resource_path_to_remove}' from main kustomization")

            # 3. Commit & Push
            commit_message = f"Delete WordPress: {domain}"
            self._commit_and_push(repo, branch, commit_message) # <-- Oper 'branch'

        finally:
            if os.path.exists(self.GIT_REPO_PATH):
                shutil.rmtree(self.GIT_REPO_PATH)

    def update_domain(self, old_domain: str, new_domain: str, package: str, db_password: str, branch: str): # <-- Tambah 'branch'
        """Update domain (operasi berbahaya). Ini akan me-render ulang semua."""
        repo = None
        old_slug = self._slugify_domain(old_domain)
        new_slug = self._slugify_domain(new_domain)
        
        old_repo_client_path = os.path.join(self.GIT_REPO_PATH, self.CLIENT_MANIFESTS_PATH, old_slug)
        new_repo_client_path = os.path.join(self.GIT_REPO_PATH, self.CLIENT_MANIFESTS_PATH, new_slug)

        try:
            repo = self._clone_repo(branch) # <-- Oper 'branch'

            # 1. Cek folder lama ada, folder baru tidak ada
            if not os.path.exists(old_repo_client_path):
                raise FileNotFoundError(f"Folder {old_slug} not found in Git.")
            if os.path.exists(new_repo_client_path):
                raise FileExistsError(f"Folder {new_slug} (for new domain) already exists.")

            # 2. Rename folder
            os.rename(old_repo_client_path, new_repo_client_path)
            logger.info(f"Renamed folder {old_slug} to {new_slug}")

            # 3. Re-render SEMUA template di folder BARU
            render_context = {
                "domain": new_domain,
                "domain_slug": new_slug,
                "db_password": db_password, # Gunakan password lama dari DB
                "db_username": "root",
                **self._get_resources(package)
            }
            
            template_folder_path = os.path.join(self.TEMPLATES_ROOT_DIR, self.TEMPLATE_DIR)
            templates_to_render = [f for f in os.listdir(template_folder_path) if f.endswith('.j2')]

            for template_name in templates_to_render:
                output_name = template_name.replace('.j2', '.yaml')
                output_path = os.path.join(new_repo_client_path, output_name)
                self._render_and_write(template_name, render_context, output_path)
            logger.info(f"Re-rendered all YAMLs for new domain {new_domain}")

            # 4. Edit Kustomization utama
            main_kustomization_file = os.path.join(self.GIT_REPO_PATH, self.MAIN_KUSTOMIZATION_PATH)
            old_resource_path = f"../../{self.CLIENT_MANIFESTS_PATH}/{old_slug}"
            new_resource_path = f"../../{self.CLIENT_MANIFESTS_PATH}/{new_slug}"

            with open(main_kustomization_file, 'r') as f:
                kustomization_data = self.yaml_parser.load(f)

            if 'resources' in kustomization_data and kustomization_data['resources']:
                # Ganti path lama dengan path baru di list
                kustomization_data['resources'] = [
                    new_resource_path if res == old_resource_path else res 
                    for res in kustomization_data['resources']
                ]
            
            with open(main_kustomization_file, 'w') as f:
                self.yaml_parser.dump(kustomization_data, f)
            logger.info(f"Updated main kustomization from {old_slug} to {new_slug}")
            
            # 5. Commit & Push
            commit_message = f"Update domain: {old_domain} -> {new_domain}"
            self._commit_and_push(repo, branch, commit_message) # <-- Oper 'branch'

        finally:
            if os.path.exists(self.GIT_REPO_PATH):
                shutil.rmtree(self.GIT_REPO_PATH)
