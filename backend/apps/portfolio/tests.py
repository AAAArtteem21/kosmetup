import base64
import shutil
import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import Client
from .models import PortfolioWork


TEST_MEDIA_ROOT = Path(tempfile.mkdtemp(prefix="zakolyuka-portfolio-tests-"))


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PortfolioApiTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.cosmetologist = Client.objects.create_user(
            username="portfolio_cosmetologist",
            email="portfolio-cosmetologist@example.com",
            password="demo-password",
            role=Client.Role.COSMETOLOGIST,
        )
        self.client_user = Client.objects.create_user(
            username="portfolio_client",
            email="portfolio-client@example.com",
            password="demo-password",
            role=Client.Role.CLIENT,
        )
        self.list_url = "/api/portfolio/works/"

    def make_upload(self):
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jXioAAAAASUVORK5CYII="
        )
        return SimpleUploadedFile("work.png", png, content_type="image/png")

    def test_cosmetologist_uploads_and_deletes_work(self):
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.post(
            self.list_url,
            {"image": self.make_upload(), "title": "Demo work", "caption": "Test caption"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        work = PortfolioWork.objects.get(pk=response.data["id"])
        self.assertTrue(work.image.storage.exists(work.image.name))
        image_name = work.image.name

        delete_response = self.client.delete(f"{self.list_url}{work.pk}/")
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(PortfolioWork.objects.filter(pk=work.pk).exists())
        self.assertFalse(work.image.storage.exists(image_name))

    def test_client_can_browse_like_and_open_work_but_cannot_upload(self):
        self.client.force_authenticate(self.cosmetologist)
        created = self.client.post(
            self.list_url,
            {"image": self.make_upload(), "title": "Demo work", "caption": "Test caption"},
            format="multipart",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        work_id = created.data["id"]
        PortfolioWork.objects.create(image=self.make_upload(), title="Second work")

        self.client.force_authenticate(self.client_user)
        detail_url = f"{self.list_url}{work_id}/"
        listed = self.client.get(self.list_url)
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual({work["title"] for work in listed.data}, {"Demo work", "Second work"})
        self.assertFalse(listed.data[0]["is_liked"])

        second_client = Client.objects.create_user(
            username="portfolio_client_2",
            email="portfolio-client-2@example.com",
            password="demo-password",
            role=Client.Role.CLIENT,
        )
        self.client.force_authenticate(second_client)
        second_client_works = self.client.get(self.list_url)
        self.assertEqual(
            {work["title"] for work in second_client_works.data},
            {"Demo work", "Second work"},
        )

        self.client.force_authenticate(self.client_user)
        liked = self.client.post(f"{detail_url}like/")
        self.assertEqual(liked.status_code, status.HTTP_200_OK)
        self.assertTrue(liked.data["is_liked"])
        self.assertEqual(liked.data["likes_count"], 1)

        viewed = self.client.post(f"{detail_url}view/")
        self.assertEqual(viewed.status_code, status.HTTP_200_OK)
        self.assertEqual(viewed.data["views_count"], 1)

        denied = self.client.post(
            self.list_url,
            {"image": self.make_upload(), "title": "Client upload"},
            format="multipart",
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        unliked = self.client.post(f"{detail_url}like/")
        self.assertFalse(unliked.data["is_liked"])
        self.assertEqual(unliked.data["likes_count"], 0)

    def test_upload_validation_rejects_unsupported_file_types(self):
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.post(
            self.list_url,
            {
                "image": SimpleUploadedFile("work.svg", b"<svg/>", content_type="image/svg+xml"),
                "title": "Unsupported image",
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(PortfolioWork.objects.exists())
