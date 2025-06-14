import board
from busio import SPI
from fourwire import FourWire
from adafruit_st7789 import ST7789

class Display_ST7789:
    def __init__(self, splash,
            width = 240,
            height = 240,
            rotation = 0,
            rowstart = 0,
            tft_cs    = board.GP17,
            tft_dc    = board.GP16,
            spi_mosi  = board.GP19,
            spi_clk   = board.GP18,
            backlight = board.GP20
        ):
        # ST7789 display setup
        spi = SPI(spi_clk, spi_mosi)
        display_bus = FourWire(spi, command=tft_dc, chip_select=tft_cs)
        self.display = ST7789(
            display_bus, rotation = rotation, width = width, height = height, rowstart = rowstart, backlight_pin=backlight
        )
        self.display.root_group = splash

if __name__ == "__main__":
    # display
    from displayio import release_displays, Group, OnDiskBitmap, TileGrid

    # init
    release_displays()
    splash = Group()
    display = Display_ST7789(splash)

    # load test image
    bitmap = OnDiskBitmap("/test.bmp")
    tile_grid = TileGrid(bitmap, pixel_shader=bitmap.pixel_shader)
    splash.append(tile_grid)

    # loop
    while True:
      pass
