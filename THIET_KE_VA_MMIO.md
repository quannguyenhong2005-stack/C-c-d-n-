# Kiến trúc và tích hợp

## Luồng hoạt động

27 MHz → DFF chia 2 → BUFG → SoC 13,5 MHz.
CPU fetch/execute/load → bus MMIO → timer/INTC/UART/cảm biến/cảnh báo/TFT.
Firmware C đọc cảm biến thật, định dạng UART, ghi các thanh ghi dashboard.
TFT phần cứng gửi SPI; không sử dụng framebuffer.

CPU là **RV32I multi-cycle**, FETCH/EXEC/LOAD; lệnh thường 2 chu kỳ, load 3 chu kỳ.
Có các CSR machine chọn lọc, ngắt ngoài qua INTC, bẫy lỗi lệnh/địa chỉ/truy cập.
Không phải single-cycle, không phải hệ điều hành/RTOS, không có M/A/C/F/D hay MMU.
Bộ test hiện có không thay cho chứng nhận tương thích ISA chính thức.

## Bootloader UART và vùng nhớ

CPU reset tại `0x0000` và thực thi bootloader từ ROM LUT. Bootloader polling cùng UART MMIO
mà ứng dụng dùng. Sau `BOOT READY`, máy tính gửi `0x55`, kích thước 32 bit little-endian,
CRC32 32 bit little-endian và dữ liệu `app.bin`. Gói hợp lệ được ghi từng từ 32 bit xuống
RAM dữ liệu và RAM lệnh. CPU đọc lại từ RAM dữ liệu để kiểm CRC32, gửi `OK` rồi nhảy
đến `0x1000`. Ứng dụng chạy `start.S` để thiết lập stack, tự kiểm tra CPU/RAM,
xóa BSS và thiết lập trap trước khi gọi `main()`.

| Vùng | Vai trò |
|---|---|
| `0x0000–0x0FFF` | Boot ROM, vùng làm việc và stack riêng của bootloader |
| `0x1000–0x37FF` | Tối đa 10 KiB chứa ứng dụng ở hai RAM. BSS và biến dùng RAM dữ liệu |
| `0x3800–0x3FFF` | Stack 2 KiB của ứng dụng, chỉ ở RAM dữ liệu |

RAM dữ liệu 16 KiB gồm tám SDPB 2048×8. `App_Instr_RAM.v` dùng cùng loại primitive,
có cổng đọc riêng theo PC và cổng ghi bật khi bootloader ghi từ căn hàng vào vùng app.
Cả ROM và RAM lệnh trả lệnh sau một cạnh clock. Thanh ghi chọn nguồn lệnh cập nhật cùng cạnh.
Khi CPU đang chạy ứng dụng, các lần ghi vùng app chỉ tác động RAM dữ liệu.
Ghi vào vùng boot từ ứng dụng gây access fault. Chế độ ROM trực tiếp dùng cho các test hồi quy.

## Các sửa đổi so với ba gói đầu vào

1. Dùng SoC 18C đã hoạt động với BH1750 làm nền; giữ nguyên clock, RAM và hai bus I2C.
2. Bỏ bus master hằng 0 trong `tang_nano_top` cũ; không đưa hai top-level khác nhau vào project chính.
3. Gộp firmware mẫu vào `firmware/main.c`; TFT nhận số đo thật, không còn dùng bộ số cố định 28/65/350.
4. Dùng một UART có FIFO RX, TX busy và polling an toàn. Không nhân đôi UART 9600 và 115200 trên cùng chân.
5. Giữ vùng địa chỉ DHT/mưa/cảnh báo/TFT của gói ngoại vi; nối vào decoder của CPU, kiểm tra quyền đọc/ghi và độ rộng.
6. DHT DATA qua đồng bộ hai tầng; tính timing theo 13,5 MHz, kiểm checksum, timeout, phạm vi số liệu,
   chuyển sign-magnitude của DHT sang signed two's complement cho CPU. Không dùng mẫu lỗi cho alarm nhiệt/ẩm.
7. Chu kỳ đọc DHT 2,1 s, chờ lần đọc đầu sau khởi động; lỗi không chặn CPU/UART/BH/RTC.
8. Còi thử thủ công tự trả về AUTO sau 2 s, không có tín hiệu thử giả thay thế số liệu cảm biến.
9. TFT sửa delay 120 ms (bản gốc dùng CLK_HZ/9 chỉ khoảng 111 ms), có chờ phục hồi sau hardware reset;
   chốt byte/DC, cập nhật đồng bộ sáu trường khi ghi STATUS, chốt theo frame,
   xóa phần thanh cũ khi số đo giảm, chuyển BCD RTC sang nhị phân cho dashboard.
10. Project chính và chẩn đoán đều chọn GW2AR-18C. Constraints mới liệt kê mọi chân mở rộng, không có placeholder.

Khối cảnh báo chạy bằng RTL theo ngưỡng CPU cấu hình; DHT/mưa được đọc bằng polling trong báo cáo.
Timer/UART/BH tiếp tục dùng INTC và trap handler của CPU. Không thêm IRQ giả cho ngoại vi mới.
TFT không có phản hồi để kết luận có màn hình thật; đọc lại MMIO chỉ xác nhận thanh ghi trong FPGA.

## MMIO

Tất cả MMIO yêu cầu LW/SW 32-bit, căn biên 4 byte. Byte/halfword hoặc địa chỉ không được liệt kê sẽ gây access fault.
Không phải toàn vùng 0x4000xxxx đều hợp lệ.

| Địa chỉ | Thanh ghi | Quyền / ý nghĩa |
|---|---|---|
| 0x10000000 | GPIO_OUT | RW, LED chương trình |
| 0x10000004 | GPIO_IN | R |
| 0x1000000C | SW | R |
| 0x10000010 | UART_TX | W, đọc trả 0 |
| 0x10000014 | UART_RX | R, pop đúng một lần cho một LOAD |
| 0x10000018 | UART_STATUS | R, bit0 RX empty, bit1 TX busy |
| 0x10000020 | KEY | R |
| 0x10000024/28 | STACK W/R TRACE | R, debug giao dịch vùng 0x3000..3FFF |
| 0x10000100/104/108/10C | TIMER | LOAD/VALUE/CTRL/STATUS, giữ giao diện timer nền |
| 0x10000200/204/208 | INTC | pending R / enable RW / id R |
| 0x10000300 | LIGHT | R, integer lux |
| 0x10000304 | BH CTRL | RW START/busy/error/done/IRQ enable |
| 0x10000308/30C/310 | RTC SEC/MIN/HOUR | R giờ hiện tại; W shadow giờ muốn đặt, BCD |
| 0x10000314 | RTC SET/STATUS | W bit0 yêu cầu đặt; R valid/error/OSF |
| 0x10000318 | RTC SNAPSHOT | R, {flags, hourBCD,minBCD,secBCD} |
| 0x40002000 | DHT TEMP | R, int32 có dấu, đơn vị 0,1°C |
| 0x40002004 | DHT HUM | R, đơn vị 0,1% |
| 0x40002008 | DHT STATUS | R, b0 valid, b1 busy, b2 error, b3 new, b4 đã thử đọc |
| 0x4000200C | DHT CTRL | W bit0 xóa cờ new; đọc 0, không ép đọc nhanh hơn 2,1 s |
| 0x40002100/104 | RAIN | R bit0 sau lọc, 1=mưa |
| 0x40002200 | UART RX alias | R, cùng FIFO USB UART |
| 0x40002204 | UART RX status alias | R bit0 có dữ liệu (ngược polarity RX-empty cũ) |
| 0x40002300 | UART TX alias | W, cùng TX USB UART; đọc 0 |
| 0x40002304 | UART TX status alias | R bit0 busy |
| 0x40002400 | TEMP LIMIT | RW 0..800, đơn vị 0,1°C |
| 0x40002404 | HUM LIMIT | RW 0..1000, đơn vị 0,1% |
| 0x40002408 | ALERT STATUS | R b0 temp,b1 hum,b2 rain,b3 alarm active |
| 0x4000240C | ALERT ENABLE | RW bit0 |
| 0x40002410 | ALERT MODE | RW bit0 auto,bit1 manual on; thử manual tối đa 2 s |
| 0x40003000 | TFT TEMP | W shadow signed integer °C; R trường đã commit |
| 0x40003004 | TFT HUM | W shadow integer %; R trường đã commit |
| 0x40003008 | TFT LUX | W shadow integer lux; R trường đã commit |
| 0x4000300C | TFT RAIN | W shadow bit0; R trường đã commit |
| 0x40003010 | TFT TIME | W shadow {hour,min,sec} nhị phân; R trường đã commit |
| 0x40003014 | TFT STATUS / COMMIT | RW, ghi để xuất bản cả sáu trường |

TFT STATUS do firmware định nghĩa: b0 lux lỗi, b1 RTC chưa đạt trạng thái OK,
b2 DHT chưa valid, b3 cảnh báo đang hoạt động. ALARM hiển thị theo b3, lỗi từng cảm biến theo b0–b2.
Khối TFT lấy một ảnh chụp các trường committed cho cả khung. Sau lần vẽ đầu, khung mới được gửi khi dữ liệu đổi.
Font 5×7, hàng, vạch phân cách và bảng màu chuyển từ `btl3/firmware/dashboard.c` sang RTL.
Số đo nhị phân đổi sang BCD qua các bước dịch/cộng 3 trước khi vẽ. RTL phát trực tiếp cửa sổ và pixel RGB565
tới GRAM của TFT, nên không cấp thêm RAM cho framebuffer. Driver ST7735S lấy chuỗi lệnh từ BTL3 và dùng
cùng bộ truyền SPI với driver ILI9341. Chọn driver tại tham số `TFT_ST7735` của top module.
Các thanh ghi DHT nhiệt/ẩm tách riêng; phần mềm ngoài firmware cần đọc STATUS/valid để tránh sử dụng dữ liệu cũ khi lỗi.

## Kiểm thử và giới hạn xác nhận

`sim/run_tests.py` chạy bộ kiểm thử Icarus. Các ca TFT kiểm đủ 256 byte SPI, khởi tạo
ILI9341/ST7735S, cửa sổ và pixel RGB565 của hai panel, đổi số, báo lỗi và chốt dữ liệu MMIO.
Ca SoC chạy firmware thật để kiểm dữ liệu cảm biến đi từ CPU tới thanh ghi TFT.
Các test cũ kiểm ISA, CSR, traps, ROM literal, native RAM, UART, IRQ, I2C và RTC.

Test tích hợp dùng ROM hành vi nhanh; test ROM riêng đối chiếu toàn bộ 12288 từ của ba ảnh ROM LUT với HEX.
DHT model rút ngắn khoảng cách lấy mẫu trong test CPU; driver bit timing vẫn theo clock thật.
Test mạch DHT riêng kiểm đủ timeout và manual alarm hết hạn. Không giả lập ngõ vào bằng cách force dữ liệu trả về CPU.
TFT được kiểm luồng giao thức/pixel, không mô phỏng tấm nền vật lý hay màu sắc/quang học.

Đã biên dịch firmware bằng GCC RV32I/Zicsr, không cần thư viện chuẩn hay phép chia phần cứng.
`python firmware/build_gcc.py app` biên dịch lại riêng mã ứng dụng để tải qua UART.
`python firmware/build_gcc.py` dựng cả ELF/HEX và LUT cho bootloader, cùng các ảnh mô phỏng.

Chưa chạy Gowin tổng hợp/Place & Route hoặc nạp kit cho bản gộp này.
Cần kiểm tài nguyên và setup/hold trên GW2AR-18C bằng Gowin, sau đó làm các bước test phần cứng trong README.
Không dùng kết quả build của project cũ để chứng minh timing của phiên bản tích hợp.
