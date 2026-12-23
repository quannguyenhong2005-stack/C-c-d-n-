# Kiểm thử tích hợp TFT BTL3

- Icarus kiểm tra elaboration Verilog-2001 của top Gowin ở cả hai cấu hình ILI9341 và ST7735S, dùng mô hình primitive Gowin.
- Ca kiểm thử trên top module mặc định giải mã SPI tại các chân TFT, xác nhận ST7735S RGB565 và cửa sổ (0,0)–(127,159).
- Mô phỏng kiểm tra tất cả 256 giá trị byte SPI, D/C và chuỗi khởi tạo dài/ngắn của hai controller.
- Ca dựng ảnh kiểm cửa sổ toàn màn, vùng cập nhật, offset ST7735S, RGB565, font và trạng thái báo lỗi.
  Ca này cũng kiểm việc chốt dữ liệu MMIO giữa lúc vẽ hai khung và chuyển các giá trị nhị phân sang thập phân.
- Ca tích hợp SoC chạy firmware và kiểm các giá trị cảm biến thực sự được ghi vào thanh ghi TFT.
- Nhật ký từng ca mô phỏng nằm trong thư mục `sim/`.

Cần chạy Synthesize và Place & Route trong Gowin để tạo bitstream mới, sau đó kiểm tra hiển thị trên kit.
Xem `README_HUONG_DAN.md` để chọn controller, nối chân, nạp FPGA và gửi ứng dụng qua COM.
