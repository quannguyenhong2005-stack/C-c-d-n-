# Tang Nano 20K — ALL IN ONE 2.0 với UART bootloader và TFT BTL3

Project tích hợp từ ba gói bạn gửi: lõi RV32I/SoC + BH1750/DS3231M,
DHT22/mưa/cảnh báo và dashboard chữ từ BTL3. Mở **ENV_MONITOR.gprj** ở thư mục này.
Đây là một gói ZIP chứa project hoàn chỉnh, không phải một file Verilog đơn lẻ.

Sau khi nạp cấu hình FPGA, CPU chạy bootloader và chờ ứng dụng `app.bin` trên USB UART.
Ứng dụng giám sát chạy từ RAM lệnh và có thể cập nhật riêng qua COM.

## 1. Phần đã tích hợp

- CPU RV32I multi-cycle, ROM lệnh, RAM dữ liệu, GPIO, UART RX/TX, timer và bộ điều khiển ngắt.
- BH1750: đo ánh sáng, đổi sang lux, báo lỗi I2C/timeout.
- DS3231/DS3231M: đọc thời gian, kiểm tra dữ liệu, đặt giờ bằng UART/S2; giữ giờ khi reset.
- DHT22/AM2302: nhiệt độ, độ ẩm, checksum, timeout, nhiệt độ âm. Lấy mẫu mỗi 2,1 giây.
- Mưa: ngõ DO active-low, đồng bộ và lọc nhiễu 10 ms.
- Cảnh báo: ngưỡng nhiệt độ/độ ẩm, mưa, còi 2 kHz và ba đầu ra LED ngoài.
- TFT SPI: dashboard **ENV MONITOR** hiển thị TEMP, HUMID, LIGHT, RAIN, TIME và ALARM từ dữ liệu MMIO do CPU ghi.
- UART duy nhất qua USB-C: **115200, 8N1, Flow control=None**. Các địa chỉ UART cũ là alias của cùng UART.

### Chọn màn hình trước khi build

Chỉnh tham số `TFT_ST7735` trong `src/tang_nano_20k_top.v`.

| Màn SPI | Tham số | Chế độ hiển thị |
|---|---|---|
| ILI9341 2,4 inch 240×320 | `TFT_ST7735 = 0` | Dashboard BTL3 đặt giữa màn ngang 320×240 |
| ST7735S 128×160 của BTL3 | `TFT_ST7735 = 1` (mặc định) | Dashboard phủ màn dọc 128×160 |

Hai màn dùng chung bảng chân TFT bên dưới. Khi chuyển màn từ BTL3 sang, đấu lại
theo bảng này vì IO76, IO77 và IO42 đã dành cho RTC, cảm biến mưa và LED mưa.
Nếu bản ST7735S bị lệch hình, chỉnh
`TFT_X_OFFSET` và `TFT_Y_OFFSET` theo panel thực tế (mặc định đều bằng 0 như BTL3).
Sau khi đổi tham số, tổng hợp và tạo lại bitstream trong Gowin.

## 2. Bảng nối dây — đọc trước khi nạp

Các số IO dưới đây là **số chân FPGA ghi trên pinout của kit**, không phải vị trí đếm từ đầu hàng cắm.
Giữ nguyên BH1750/RTC của bản trước. Các chân mở rộng là phương án nối dây mới của gói này.
Mọi tín hiệu logic nối FPGA phải ở mức **3,3 V**, chung GND.

| Thiết bị | Chân thiết bị | Chân FPGA / tên cổng |
|---|---|---|
| BH1750 | SCL | IO73 / i2c_scl |
| BH1750 | SDA | IO74 / i2c_sda |
| BH1750 | ADDR | GND, địa chỉ 0x23 |
| DS3231/DS3231M | SCL | IO75 / rtc_scl |
| DS3231/DS3231M | SDA | IO76 / rtc_sda |
| DHT22 | DATA | IO72 / dht_data |
| Mưa | DO | IO77 / rain_in, 0 = mưa |
| Còi | ngõ điều khiển transistor/module | IO86 / buzzer, PWM 2 kHz |
| LED nhiệt độ ngoài | đầu vào active-high | IO30 / led_temp |
| LED độ ẩm ngoài | đầu vào active-high | IO31 / led_humidity |
| LED mưa ngoài | đầu vào active-high | IO42 / led_rain |
| TFT SPI | SCK / CLK | IO27 / tft_sck |
| TFT SPI | SDI / MOSI / SDA | IO28 / tft_mosi |
| TFT SPI | CS | IO25 / tft_cs_n |
| TFT SPI | DC / RS | IO26 / tft_dc |
| TFT SPI | RESET / RST | IO29 / tft_reset_n |
| TFT SPI | SDO / MISO | không nối, driver chỉ ghi |
| UART USB-C tích hợp | FPGA TX / RX | IO69 / IO70, không cần dây ngoài |
| Nút S1 / S2 trên kit | bootloader UART / đặt giờ mẫu | IO88 / IO87 |
| Clock trên kit | 27 MHz | IO4 |
| LED0..LED5 trên kit | active-low | IO15..IO20 |

- BH1750, RTC và DHT22: cấp 3,3 V, chung GND. SDA/SCL mỗi bus I2C cần pull-up về 3,3 V
  (thường đã có trên module, nếu thiếu dùng khoảng 4,7 kΩ). DATA DHT22 cần pull-up 4,7–10 kΩ.
- Module mưa: dùng DO, không dùng AO. Nếu module cấp 5 V, phải chuyển mức DO trước khi vào FPGA.
- LED rời cần điện trở hạn dòng. Còi tải lớn/còi từ cần transistor hoặc module đệm, không lấy công suất trực tiếp từ IO86.
- TFT: cấp VCC/đèn nền theo đúng module; mức SCK/MOSI/CS/DC/RST là 3,3 V.
  BL/LED không được điều khiển trong project; phải cấp đèn nền đúng mạch của module.
- Các chân TFT dùng chung chức năng với LCD/FPC của kit: không cắm thêm màn hình FPC vào các tín hiệu đó.
  IO72/73/74/75/86 cũng có chức năng HSPI, không dùng đồng thời thêm HSPI.
- Ba LED cảnh báo ngoài là tùy chọn; sáu LED sẵn trên kit vẫn dùng để quan sát SoC.

## 3. Build và nạp bằng Gowin trên Windows

1. Giải nén ZIP vào một thư mục mới, ví dụ `C:/FPGA/TangNano20K_ALL_IN_ONE`.
2. Mở `ENV_MONITOR.gprj`. Đặt **Top Module = tang_nano_20k_top** trong cấu hình tổng hợp.
3. Kiểm tra Device **GW2AR-18C**, package **QN88**, speed **C8/I7**,
   part `GW2AR-LV18QN88C8/I7`. Không chọn GW2AR-18 không có C.
4. Chạy **Synthesize**, sau đó **Place & Route**. Chờ hoàn tất; xem báo cáo tài nguyên/timing.
   Clock gốc 27 MHz, clock SoC 13,5 MHz. Setup/Hold phải được kiểm tra trên build mới.
5. Mở Programmer, chọn đúng **GW2AR-18C**, thao tác **SRAM Program**.
6. Chọn file `.fs` vừa sinh của project này, thường là `impl/pnr/ENV_MONITOR.fs`.
   Nếu tên output khác, chọn file mới trong `impl/pnr`, đối chiếu thời gian tạo; không dùng `.fs` của bản cũ.
7. Đóng Tera Term hoặc chương trình đang giữ cổng COM. Mở PowerShell trong thư mục `firmware` và chạy:

   ```powershell
   python -m pip install pyserial
   python send_app.py COM12 app.bin
   ```

   Đổi `COM12` thành cổng UART USB của kit. Khi script báo đã mở cổng, giữ S1 khoảng nửa giây rồi thả.
   CPU gửi `BOOT READY`. Script gửi ứng dụng qua UART **115200 8N1**, rồi in `OK` và các báo cáo.
8. Để gửi lệnh như `HELP` hoặc `STATUS`, bấm Ctrl+C để script đóng COM, sau đó mở Tera Term ở
   115200 baud, 8 bit dữ liệu, không parity, 1 stop bit, Flow=None. Không nhấn S1 ở bước này.
   S1 sẽ đưa CPU về bootloader, lúc đó gửi lại app bằng script.

Gói có sẵn **`firmware/app.bin`** và ROM bootloader đã tạo. Bạn có thể build Gowin ngay với mã này.
**Cần Gowin để tạo file `.fs` mới.** Gói chứa cấu hình project và các nguồn build.
Với chế độ SRAM Program, mất nguồn sẽ mất cả cấu hình FPGA lẫn ứng dụng trong RAM.

### Cập nhật firmware sau lần nạp FPGA đầu tiên

Khi chỉ sửa `firmware/main.c`, chạy `python firmware/build_gcc.py app` từ thư mục project,
rồi gửi `firmware/app.bin` mới qua COM. Lệnh này dùng `riscv64-unknown-elf-gcc` và
`riscv64-unknown-elf-objcopy` trong PATH, hoặc theo biến môi trường `RISCV_CC` và
`RISCV_OBJCOPY`. Chạy `python firmware/build_gcc.py` và build lại Gowin khi sửa bootloader.
Nếu gặp `ERR SIZE`, `ERR CRC` hoặc `ERR TIMEOUT`, mở lại script và nhấn S1 để gửi lại.

Có thể chạy `python verify_project.py` để kiểm tra nguồn/firmware/project và
`python validate_build.py impl` sau khi Gowin build xong để kiểm tra thêm báo cáo có sẵn.

## 4. Kết quả UART và lệnh kiểm thử

Ví dụ định dạng, **các số sau chỉ là minh họa**:

```text
BOOT RAM OK NATIVE8
RV32I SoC boot (Tang Nano 20K)
ALL IN ONE 2.0 / RV32I multi-cycle / 115200 8N1
#001 LUX=00074(OK) TIME=19:30:01(OK) T=28.5C H=65.5%(OK) RAIN=0 ALARM=0
```

Báo cáo tự in khoảng mỗi giây, BH1750 chờ chuyển đổi 180 ms.
DHT22 có thể hiện WAIT ở những dòng đầu: đợi ít nhất 3–5 giây.
DHT lỗi thì in `--.-`, không dùng số cũ để kích cảnh báo nhiệt/ẩm.
Mưa vẫn có thể kích còi độc lập với DHT.

Gõ chữ IN HOA, nhấn Enter (CR hoặc CRLF). Local echo trong Tera Term có thể bật để thấy chữ đang gõ.

| Lệnh | Tác dụng |
|---|---|
| `HELP` | Danh sách lệnh |
| `STATUS` | In thêm một báo cáo và cập nhật TFT; số thứ tự là #000 |
| `TIME 19:30:00` | Gửi yêu cầu đặt giờ RTC; kiểm tra kết quả ở các dòng sau |
| `TEMP 350` | Ngưỡng nhiệt độ 35,0°C, phạm vi 0..800 đơn vị 0,1°C |
| `HUM 800` | Ngưỡng độ ẩm 80,0%, phạm vi 0..1000 đơn vị 0,1% |
| `TEST` | Bật chế độ còi thủ công khoảng 2 giây rồi trở lại tự động |
| `ALARM OFF` | Tắt còi/LED cảnh báo |
| `ALARM ON` | Bật lại cảnh báo tự động |

Ngưỡng mặc định 35,0°C và 80,0%. Ngưỡng/chế độ trở về mặc định khi S1 reset.
S2 đặt giờ mẫu **12:34:56**, không phải nút yêu cầu đọc cảm biến.
Trong chế độ thủ công, ba LED vẫn phản ánh các nguyên nhân cảm biến tương ứng; không bắt buộc cả ba cùng sáng.

## 5. Thứ tự test toàn hệ thống

1. **CPU/RAM/UART/timer:** thấy BOOT RAM OK, banner và báo cáo tiếp tục. LED0 nháy.
   Nếu BOOT RAM FAIL/CPU FAULT thì dừng kiểm tra cảm biến, gửi log và báo cáo build mới.
2. **BH1750:** che rồi chiếu sáng, `LUX` thay đổi và `(OK)`.
3. **RTC:** chờ `TIME` tăng giây. Gửi TIME để đặt giờ; reset S1 không tự đặt lại giờ.
   `CHECK` là đang chờ quan sát giây đổi. `SET-TIME` cần đặt lại giờ sau mất nguồn RTC.
4. **DHT22:** sau vài giây thấy T/H và `(OK)`. Rút DATA rồi chờ lần lấy mẫu sau:
   phải thấy `DHT-ERR`, sau đó nối lại để thử phục hồi.
5. **Mưa:** DO=1 khô → RAIN=0; DO=0 kéo dài trên 10 ms → RAIN=1, cảnh báo hoạt động.
   Có thể kiểm tra DO bằng GND/3,3 V khi đã tháo ngõ ra module, không chập đầu ra module đang cấp điện.
6. **Ngưỡng/còi:** thử TEST; thử ALARM OFF/ON.
   Khi DHT đang OK, dùng TEMP 0 để kiểm tra cảnh báo với nhiệt độ dương, rồi TEMP 350 để phục hồi.
   Dùng HUM 0 rồi HUM 800 để thử độ ẩm. Nếu môi trường vẫn vượt ngưỡng hoặc đang mưa, còi vẫn kêu khi AUTO trở lại.
7. **TFT:** sau khi lên nguồn và driver khởi tạo xong, kiểm tra tiêu đề ENV MONITOR và các nhãn.
   Sau khi gửi `app.bin`, kiểm tra giá trị lux thay đổi theo ánh sáng và giờ hiển thị là HH:MM:SS.
   DHT hoặc lux lỗi hiển thị ERR. RTC chưa hợp lệ hiển thị --:--:--.
8. **UART RX/đặt giờ:** HELP, STATUS, TIME hợp lệ và TIME sai như 29:00:00 phải bị từ chối.

TFT sử dụng nhiệt độ và độ ẩm dạng số nguyên do firmware hiện tại công bố qua MMIO.
Tera Term hiển thị thêm phần thập phân. RAIN hiển thị DRY/WET và ALARM hiển thị OK/WARN.

TFT là giao tiếp chỉ ghi: firmware không thể tự biết màn hình đã cắm hay hình đã lên.
Ngõ mưa số cũng không phân biệt dây bị tháo với trạng thái khô khi có pull-up.

LED trên kit: LED5 heartbeat phần cứng; LED0 CPU/timer/ngắt;
LED1 đổi khi báo cáo; LED2 hoạt động RX/lỗi chờ TX; LED3 BH thành công; LED4 RTC hợp lệ đã quan sát giây đổi.

## 6. RTC vẫn I2C-ERR như ảnh trước

Ảnh gần nhất của bạn đã có lux thay đổi nhưng RTC báo I2C-ERR.
Phiên bản này giữ bus RTC riêng: **SCL=IO75, SDA=IO76**, địa chỉ 0x68.
Kiểm tra VCC/GND, pull-up 3,3 V, không nhầm SQW/32K với SCL/SDA và không nối sang IO73/74.
Chỉ khi I2C đọc thành công mới xử lý chuyện đặt giờ; lệnh TIME không sửa được đứt dây hoặc thiếu ACK.
Không nối hai cặp I2C với nhau khi chạy bản này vì hai bộ điều khiển hoạt động độc lập.

## 7. Tài liệu trong gói

- `THIET_KE_VA_MMIO.md`: kiến trúc, MMIO, các quyết định sửa/tích hợp.
- `sim/run_tests.py` và các tệp nhật ký trong `sim/`: kiểm thử và kết quả mô phỏng.
- `firmware/build_gcc.py`: build boot ROM và app. Thêm đối số `app` để chỉ build ứng dụng.
- `reference_inputs/`: hai ZIP ngoại vi gốc để đối chiếu, không được thêm trực tiếp vào Gowin.

Nguồn đối chiếu: [pinout Sipeed v1.3](https://dl.sipeed.com/fileList/TANG/Nano_20K/1_Datasheet/Sipeed%20Tang%20nano%2020K%20Datasheet%20V1.3-en_US.pdf),
[AM2302 Aosong](https://www.aosong.com/uploadfiles/2025/04/20250417105409216.pdf),
[ILI9341 datasheet](https://files.waveshare.com/upload/e/e3/ILI9341_DS.pdf).
