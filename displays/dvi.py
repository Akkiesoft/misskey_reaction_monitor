class Display_DVI:
    def __init__(self, splash, width=320, height=240, color_depth=8):
        # DVI display setup
        import board
        import picodvi
        import framebufferio
        self.fb = picodvi.Framebuffer(
            width=width, height=height, color_depth=color_depth,
            clk_dp=board.GP14, clk_dn=board.GP15,
            red_dp=board.GP12, red_dn=board.GP13,
            green_dp=board.GP18, green_dn=board.GP19,
            blue_dp=board.GP16, blue_dn=board.GP17)
        self.display = framebufferio.FramebufferDisplay(self.fb)
        self.display.root_group = splash

if __name__ == "__main__":
    # display
    from displayio import release_displays, Group, OnDiskBitmap, TileGrid

    # init
    release_displays()
    splash = Group()
    display = Display_DVI(splash, color_depth=16)

    # load test image
    bitmap = OnDiskBitmap("/test.bmp")
    tile_grid = TileGrid(bitmap, pixel_shader=bitmap.pixel_shader)
    splash.append(tile_grid)

    # loop
    while True:
      pass