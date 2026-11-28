# PDZ Image Metadata

Plugin độc lập để xoá metadata ảnh trong **ChatGPT Work / Codex có môi trường
chạy Python**. Plugin gồm một skill và script Pillow, dùng thuật toán dựng lại
ảnh từ pixel của ứng dụng PDZ. Mã xử lý chạy trong môi trường thực thi của phiên
làm việc; plugin không gọi API hay gửi ảnh tới máy chủ riêng của tác giả.

## Cài từ GitHub

Repo có sẵn marketplace tại `.agents/plugins/marketplace.json`.
Với Codex CLI có hỗ trợ plugin marketplace, chạy:

```sh
codex plugin marketplace add nguyenvanpho/download-and-remove-metadata-image-chatgpt
```

Sau đó mở Plugins trong ứng dụng desktop hỗ trợ marketplace, chọn nguồn
**PDZ Tools**, cài **PDZ Image Metadata** và mở chat mới. Trong ChatGPT Work,
chọn plugin bằng `@` khi giao diện hỗ trợ. Ví dụ:

> Xoá metadata của các ảnh đính kèm và trả lại file PNG, gom thành một ZIP.

## Nhập gói vào ChatGPT

Tải `pdz-image-metadata-v1.0.0.zip` trong
[Releases](https://github.com/nguyenvanpho/download-and-remove-metadata-image-chatgpt/releases/tag/plugin-v1.0.0),
hoặc tự đóng gói bằng lệnh ở phần phát triển. Trong ChatGPT Work có Plugin
Creator, đính kèm ZIP và yêu cầu:

> Dùng Plugin Creator để nhập gói plugin đính kèm vào tài khoản của tôi.

Cài plugin đã tạo và dùng trong một chat có công cụ thực thi Python và truy cập
file đính kèm. Các lựa chọn nhập plugin, marketplace và thực thi mã phụ thuộc
vào phiên bản ứng dụng, tài khoản và chính sách workspace. Gói này cung cấp
skill và script; phiên chat chỉ hỗ trợ văn bản sẽ không chạy được script.

Xem tài liệu chính thức về [đóng gói và marketplace](https://developers.openai.com/plugins/build/plugins)
và [skill kèm script xử lý file](https://developers.openai.com/plugins/build/skills).

## Chức năng

- Xử lý một hoặc nhiều file do người dùng cung cấp.
- Loại EXIF/GPS, XMP, IPTC, text chunk PNG và metadata nhúng khác bằng cách
  tạo ảnh mới chỉ từ pixel đã giải mã.
- Tự áp dụng EXIF orientation để ảnh không bị xoay sai sau khi bỏ EXIF.
- Mặc định xuất PNG; hỗ trợ JPEG, WebP hoặc giữ PNG/JPEG/WebP của nguồn.
- Giữ kích thước gốc; chỉ resize khi người dùng yêu cầu.
- Giữ alpha cho PNG/WebP; chọn màu nền khi xuất JPEG.
- Không ghi đè ảnh nguồn hoặc file đầu ra đã tồn tại. Có thể gom file vào ZIP.
- Báo kết quả JSON cho từng file; một ảnh lỗi không chặn những ảnh còn lại.

Ảnh JPEG/WebP được mã hoá lại khi chọn các định dạng này, có thể thay đổi chất
lượng. ICC cũng bị loại mặc định; `--keep-icc` giữ lại profile màu khi cần.
Chế độ `preserve` chuyển các định dạng tĩnh khác như BMP/GIF/TIFF sang PNG.
Ảnh động và TIFF nhiều trang được báo lỗi để tránh mất frame/trang.
Giới hạn mỗi file: 100 MiB và 50 megapixel.

Plugin chỉ xoá metadata nhúng, không xoá watermark nhìn thấy hoặc watermark
nằm trong pixel và không xác nhận nguồn gốc ảnh.

## Chạy trực tiếp bằng Python

Yêu cầu Python 3.9+ và Pillow:

```sh
python -m pip install -r plugins/pdz-image-metadata/requirements.txt
python plugins/pdz-image-metadata/skills/remove-image-metadata/scripts/clean_images.py "anh.png" "anh 2.jpg" --output-dir output/cleaned --zip output/cleaned-images.zip
```

Chọn định dạng, chất lượng hoặc resize:

```sh
python plugins/pdz-image-metadata/skills/remove-image-metadata/scripts/clean_images.py "anh.png" --output-dir output/cleaned --format jpeg --quality 95 --max-size 2048 --background "#ffffff"
```

Script in JSON ra stdout. Exit code `0`: tất cả ảnh và ZIP thành công;
`1`: có lỗi xử lý ảnh hoặc tạo ZIP; `2`: đối số dòng lệnh không hợp lệ.
Trong báo cáo, `failed` đếm ảnh lỗi; lỗi ZIP nằm trong `errors` với trường
`archive`. Các ảnh thành công vẫn có trong `files` khi batch có lỗi.
Lệnh chỉ đọc các file được chỉ định, không tự quét thư mục hay tải URL.

## Phát triển và đóng gói

Từ thư mục gốc repo:

```sh
python -m unittest discover -s tests -v
python tools/package_metadata_plugin.py
```

Kết quả: `release/pdz-image-metadata-v1.0.0.zip`. ZIP chỉ chứa plugin và các
file cần thiết, có thể chuyển sang máy khác mà không cần ứng dụng desktop.
Workflow `Metadata Plugin` kiểm thử và đóng gói trên Linux/Windows; tag
`plugin-v1.0.0` phát hành ZIP riêng, độc lập với phiên bản exe.

Giấy phép MIT trong thư mục plugin áp dụng cho plugin này.
