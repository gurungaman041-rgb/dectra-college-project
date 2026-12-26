import qrcode

# Enter the data you want in your QR code
data = input("Enter the text or URL to encode: ")

# Create QR code
qr = qrcode.QRCode(
    version=1,
    error_correction=qrcode.constants.ERROR_CORRECT_H,
    box_size=10,
    border=4
)

qr.add_data(data)
qr.make(fit=True)

# Generate QR code image
img = qr.make_image(
    fill_color="black",
    back_color="white"
)

# Save QR code
img.save("my_qrcode.png")

print("QR Code generated successfully!")
print("Saved as my_qrcode.png")
