# Changelog

## Plugin PDZ Remove Image Metadata v1.0.1
- Chuyển toàn bộ mã plugin, kiểm thử và workflow phát hành sang
  [repo riêng](https://github.com/nguyenvanpho/pdz-remove-image-metadata).
- Marketplace của repo desktop dẫn đến nguồn plugin mới.

## Plugin PDZ Image Metadata v1.0.0
- Tách workflow xoá metadata thành plugin độc lập gồm skill và script Python/Pillow.
- Hỗ trợ ảnh đính kèm, batch, xuất PNG/JPEG/WebP, áp dụng EXIF orientation và gom ZIP.
- Thêm marketplace để cài từ GitHub, lệnh đóng gói và CI kiểm thử Windows/Linux.
- Giữ nguyên phiên bản ứng dụng desktop v1.0.2.

## v1.0.2
- Thêm checkbox "Giữ cấu trúc thư mục con khi lưu" khi xử lý cả thư mục có gồm thư mục con.
- Khi bật, giữ các cấp thư mục tương đối từ nguồn; ảnh ở gốc nguồn nằm ngay trong thư mục đích.
- Mặc định tắt để giữ cách lưu chung một thư mục; không áp dụng cho chọn từng file hoặc download URL.

## v1.0.1
- Tab "Xoá metadata ảnh trên máy": chọn chế độ nguồn (Cả thư mục / Chọn từng file) trước khi chọn,
  tránh nhầm lẫn; ô "Gồm thư mục con" chỉ áp dụng cho chế độ thư mục.
- Hiện số ảnh tìm thấy; quét lại khi bắt đầu; bỏ qua folder lưu nếu nằm trong thư mục nguồn.

## v1.0.0
- Tab "Download từ URL": dán nhiều URL (1 hoặc nhiều dòng), tải song song, xoá metadata.
- Tab "Xoá metadata ảnh trên máy": xử lý hàng loạt, đa nhân CPU.
- Xuất JPG / WEBP / PNG / Giữ nguyên; chất lượng; giới hạn cạnh dài; nền cho ảnh trong suốt; giữ ICC.
- Báo lỗi chi tiết sau khi chạy, copy / chạy lại URL lỗi, lưu pdz_errors.txt.
- Logo & icon PdzTools.
