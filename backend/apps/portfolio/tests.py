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
            "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEklEQVR4nGM8Ma2CgYGBiQEMABaCAdrnCreoAAAAAElFTkSuQmCC"
        )
        return SimpleUploadedFile("work.png", png, content_type="image/png")

    def make_video(self, name="clip.mp4", content_type="video/mp4"):
        if name.endswith(".webm"):
            payload = b"\x1a\x45\xdf\xa3" + b"\x00" * 64
        else:
            payload = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64
        return SimpleUploadedFile(name, payload, content_type=content_type)

    def test_cosmetologist_uploads_and_deletes_work(self):
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.post(
            self.list_url,
            {"image": self.make_upload(), "title": "Demo work", "caption": "Test caption"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["media_type"], "image")
        self.assertIsNone(response.data["video"])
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

        corrupt = self.client.post(
            self.list_url,
            {
                "image": SimpleUploadedFile("work.png", b"broken bytes", content_type="image/png"),
                "title": "Corrupt image",
            },
            format="multipart",
        )
        self.assertEqual(corrupt.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", corrupt.data)
        self.assertFalse(PortfolioWork.objects.exists())

    def test_cosmetologist_uploads_video_work_and_delete_removes_file(self):
        self.client.force_authenticate(self.cosmetologist)
        response = self.client.post(
            self.list_url,
            {"video": self.make_video(), "title": "Video work", "caption": "Clip"},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["media_type"], "video")
        self.assertIsNone(response.data["image"])
        self.assertTrue(response.data["video"])
        work = PortfolioWork.objects.get(pk=response.data["id"])
        self.assertEqual(work.media_type, "video")
        self.assertTrue(work.video.storage.exists(work.video.name))
        video_name = work.video.name

        webm = self.client.post(
            self.list_url,
            {"video": self.make_video("clip.webm", "video/webm"), "title": "WebM work"},
            format="multipart",
        )
        self.assertEqual(webm.status_code, status.HTTP_201_CREATED, webm.data)
        self.assertEqual(webm.data["media_type"], "video")

        listed = self.client.get(self.list_url)
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(listed.data[0]["media_type"], "video")
        self.assertEqual(listed.data[0]["title"], "WebM work")
        self.assertEqual(listed.data[1]["video"], response.data["video"])

        delete_response = self.client.delete(f"{self.list_url}{work.pk}/")
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(work.video.storage.exists(video_name))

    def test_video_upload_validation_and_media_choice(self):
        self.client.force_authenticate(self.cosmetologist)
        cases = [
            {
                "video": SimpleUploadedFile("clip.avi", b"RIFF....AVI ", content_type="video/x-msvideo"),
                "title": "Avi video",
            },
            {
                "video": SimpleUploadedFile("clip.mp4", b"not a real video", content_type="video/mp4"),
                "title": "Broken video",
            },
            {"image": self.make_upload(), "video": self.make_video(), "title": "Both media"},
            {"title": "No media"},
        ]
        for payload in cases:
            response = self.client.post(self.list_url, payload, format="multipart")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, payload)
        self.assertFalse(PortfolioWork.objects.exists())

    def test_view_counter_returns_fresh_atomic_count(self):
        work = PortfolioWork.objects.create(
            image=self.make_upload(), title="Counted work", views_count=5
        )
        self.client.force_authenticate(self.client_user)
        detail_url = f"{self.list_url}{work.pk}/"
        first = self.client.post(f"{detail_url}view/")
        second = self.client.post(f"{detail_url}view/")
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data["views_count"], 6)
        self.assertEqual(second.data["views_count"], 7)
        work.refresh_from_db()
        self.assertEqual(work.views_count, 7)
        listed = self.client.get(self.list_url)
        self.assertEqual(listed.data[0]["views_count"], 7)

    def test_anonymous_visitor_can_browse_portfolio_but_not_modify_it(self):
        work = PortfolioWork.objects.create(image=self.make_upload(), title="Public work")
        anonymous = self.client_class()
        listed = anonymous.get(self.list_url)
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual([item["title"] for item in listed.data], ["Public work"])
        self.assertFalse(listed.data[0]["is_liked"])

        detail_url = f"{self.list_url}{work.pk}/"
        detail = anonymous.get(detail_url)
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertNotIn("liked_by", detail.data)

        for method, url, data in (
            ("post", self.list_url, {"image": self.make_upload(), "title": "Denied"}),
            ("delete", detail_url, None),
            ("post", f"{detail_url}like/", None),
            ("post", f"{detail_url}view/", None),
        ):
            if method == "post" and data is None:
                response = getattr(anonymous, method)(url)
            elif data is None:
                response = getattr(anonymous, method)(url)
            else:
                response = getattr(anonymous, method)(url, data, format="multipart")
            self.assertIn(
                response.status_code,
                (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                (method, url, response.status_code),
            )
        self.assertTrue(PortfolioWork.objects.filter(pk=work.pk).exists())
        work.refresh_from_db()
        self.assertEqual(work.views_count, 0)


class MediaServingSecurityTests(APITestCase):
    list_url = "/api/portfolio/works/"

    def make_upload(self):
        return PortfolioApiTests.make_upload(self)

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory(prefix="kosmetup-media-security-")
        self.addCleanup(self.media_dir.cleanup)
        media_settings = override_settings(MEDIA_ROOT=Path(self.media_dir.name))
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.pro = Client.objects.create_user(
            username="media-pro",
            email="media-pro@example.com",
            password="Strong-Password-932!xyz",
            role=Client.Role.COSMETOLOGIST,
        )

    def test_media_files_are_not_served_when_disabled(self):
        self.client.force_authenticate(self.pro)
        created = self.client.post(
            self.list_url,
            {"image": self.make_upload(), "title": "Private media"},
            format="multipart",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        with override_settings(DEBUG=False, SERVE_MEDIA_FILES=False):
            denied = self.client.get(created.data["image"])
        self.assertEqual(denied.status_code, status.HTTP_404_NOT_FOUND)
        with override_settings(DEBUG=False, SERVE_MEDIA_FILES=True):
            allowed = self.client.get(created.data["image"])
            self.assertEqual(allowed.status_code, status.HTTP_200_OK)
            allowed.close()
