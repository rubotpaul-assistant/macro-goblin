"""How this server introduces itself in the MCP handshake.

Claude reads the icon only as an inline PNG or JPEG of 64 to 128 px under 10 KB,
and drops serverInfo past about 16,000 characters, so the PNG is written out
here instead of linked. The drawing it comes from is public/goblins/macro.svg
in Geoffe-Ga/creekmasons-auth.
"""

from mcp.types import Icon

WEBSITE_URL = "https://geoffe-gallinger.com/workshop/macro-goblin/"
INSTRUCTIONS = (
    "Macro Goblin keeps a food log and a catalog of saved foods for the signed-in account. Search "
    "saved foods before logging a new one, so a food keeps one set of per-serving numbers. "
    "History entries carry the IDs that corrections and deletions need. Dates are in the "
    "account's own time zone. macro_show_dashboard draws today's totals as a card."
)
_PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAMAAAD04JH5AAAAwFBMVEXhxpc+YySa01Z/cFfNtIobGBWLvU4gHRfufBqQxl"
    "EnJBpOiSv7+fT6gho3NihVdjIRDQttnDl7p0UvKyNNZy5SkS1ymEGThWzDq4M5SSNLRjVGUyx1Z1CqlXNmWkZmhzssNR2F"
    "dVqtpJVyozy5o311RBiITRihjm05WCJgfjhraWKArUm3YxlTNBhEPC/JaxmqXRlmPRitqqTZcxrQzcXj4dtELReRURmPfW"
    "EwQx7g3tddU0B9sETw7uaSj4jcwZTB3M3zAAAAQHRSTlP/////////////////////////////////////////////////"
    "////////////////////////////////////73leyQAACrdJREFUeNrtW413mzgMz+5GKM4CCZAQEiDks+mapu1l14+1u/"
    "3//9XZkr8Ak0J3vXv3Xvy6pLPB+lmSJVlWO5//49Y5AzgDOAM4AzgDOAM4A/h/A5hA+y8ATNJFMj24QUBIELiHabJIJ/8e"
    "gDSZBlalkWmS/hsA1onLyNmVxnrdZP3BANIXgsSrHMBee5Z+IID1CxCSHNBp81768bL+KAALtnpJB+QOTcKAT9q7+BAAy6"
    "kgD6TjcD72/S5tvj+eh9NcDtGP6fKfB5ASXCL7F3vjrlNq3bEX82H6HEn/aQARn5uuPfSBYKmxPj8k8rGnVgDetGYLOXF4"
    "XSWuQHRDWzy4eNOKKgBZEGQnH36CKelP7NeTRwh+LJ49zQNBkwHIBsyGnJDapZjTO00eIXji6csTGsWs2SBDAJPAgm1cy7"
    "M1wRnt+ZvkAcKQP0/WpyRKSQYTCQA3T40mHPh840b0KYIxR3Cokf6U84gD+OyKzRMYmZZw+n5D+hSBzxEkRvYHYkO7XAcO"
    "aEDYp+GNlNuXYWP6jAd8vtS0HknuwAFMeQ8DNq3IbYqL8VrQpwg8fGtaa0/FKOwCZWIpp6OyBYKZ4lb0KYIY3yvPRoSZYB"
    "98F6CQJQKraBKYglBY120BXBN48WBivyCXcAAR0iBCFw9phQFeS/pKCBoL1gehfQTRRRxAiirJbRgbfypogG3l3fYAujm8"
    "qrTgSbI/9nHjpRwAGgLLd8KKGFJcxrw1fYpgju8KdmbKnTi+JcwA+oIDYJ073IIwRnHLnJUYIJ2v0QgXxgQLMmF7BfvHDm"
    "Dj+tFRZEKHvjSzdG8GvFEawLz+leddsWjA4AlLY6AFfJ3Km84oEcpqCa2Dppn933WUK0HL3AEVlFsA/T3EQ2HZLBrGmD0E"
    "Nexw2yvdmYNb60kCSDHKghcdH5nFLHOKrJk63M2xbhYEsu+CYzSPOajBGbe99F/OSQBWO1UBicuVAGUnxWDjEqDfcWYDtn"
    "0GtMH3TCGoGUM1tIits1/0oycQAPSV0unmmr0SEqA06BIG7tco+uoO6HIoFQnAPMaMkWbhyJxDFpzRAChZO91XTQyWtMKO"
    "x2gEyy/QloypA6mbdWNojy1kv+tzBiMuYaJ4TKi03VmtGBNCZTBD1usDi/78wtufU4tyiU9ZOwbabonNTzv8lVPcHTIqzt"
    "Q+eB2uQE5EuIwhTkWsQNKgVALaESKA2jFnKOYgoEer4avaA1khLL9EqzVmMhhSBOw7tuTmcLrEIoPlF60tB7SLKdWJMaHu"
    "VgwTroZD9j1GWpfFcwGimiFORMDNhStecnH2b9/w20XAp8aEMWTsd3BeprHaHlAAFrhctlp/yKHibmE66FzRRX5lU/9Bw1"
    "n3D/bbV7rMq7fGYrG/gbFDmB6ZsigBmBDBAvYobb4wmCHqDRlEjAbbZNaAUYkoEe+tMTmFD5OyZSEDyKR8NEuUFuDDPn+0"
    "QMSl6kV/XBMA8xguS0wpNSCpnA3XRGwEzoLhq+SfZPM3odXfqiIwjnEpvg4lA3iEta4eThMZ+3C8K9QgXdE0Ij/cpmPUBa"
    "y4VGWclBhOxzwsAQuCL+Q8TlFb7Ydg84/qNjSOYeSRr6Cx87OtQpHK8XyB4IQQVnjC4j6SG5slKtrSZIgMY2AIKMO9MI7d"
    "eBaOXaSxMOcH+AmA7YRXBKBcEZrb72Krfa+aYtMYt0R6Kqt8WtABpLauBgIAd6HS4Xz/Xu+MymNMPNKrSvp2Wpch4dYIDA"
    "dVRB2Acrl//VXvjktjLPgDmnm8C8NwFxOrJIByimbGz8ljkEIRwImApNudovzZGPvmAQkLbegMO683wuYxtZqdyhFxJbHH"
    "0pMIACzsIsaQDELhK0hg0iGmtzgGUQUl3xv1RBvRo4d7MkklchFgfnAXqENZJfDkYbg/ns/nMylpdwyxOcb4zxp5BJD8PJ"
    "klS1U2BlxZIS2gh95Ieh7OXMhUDrSsNSEhfWDIfv/EyVP290AEleNqx5yPgwjSlYaocvhgUMKYFPPEeup8zDIExEP6o14Y"
    "53kex8QuS8CQJxQZwUGsTHH5BOR7nLhtTFzTLtSFEZLfEbULL99OVEbFM3TxXAjpSLewalPiHmJcD5f/CRPs0OdeNsmUpo"
    "Usglc4gHQhIavS1TUMYC/ukP/PcqYgiRqmateupGBzg4+LH8+InrDnrCIPN/eb7Xb7uN1uNvc3DyKfDRzIJSuDtNNpnCue"
    "KRHMhCHqzuMidTZ6c7c/Xlz09Xax53s5p/SJyggR95At1k2T1Qtb5tIczvtcUYcF3j8y93vRvyi3/i1HEDL6RRmR6VPDbH"
    "kqsokEjCpYQVuu/WG7p8tmdDZVABSBjYFIXrjY4EiKitg5eUECr9B9OM8leaB+S6lTOo+MzK0JwaM8WObPu9DD/eCFu5yU"
    "t+Kp+4IlPzTTMEK7pdnsgTo0Nt29AQCOWFYegh+SlnjU83YlY3QCwOQn5u+IJE/l8XjsK4L9OzayN7FgC9ifdUfAQZTMce"
    "f0NYmWQLRB4EVi/Ru2EYxagNh71QYOqSGANdGSuMCAY4nOno3cGRAc0ZV6PS4Cz4Nf2wII1DXdzZ1J5/v3DFatEtiU4+Hu"
    "OcddkD9/6o3aiCAKZBKZ3HHNLuk8brhHAwseAAClXfSSFY9YD2DyooS/BXPzYBB4f1PDAqLHoiRw3YBYprucWgCX8lrBuj"
    "/2lc5XBA7msA4AQ59FKbvbn6xTvPduZogSdQe5F6oPOv9Q1vc9IVUt7B9tdS0RfZZRWJQkURNTPJnK5W+Usad7yyDw/oXJ"
    "HexxG2Lc4j61vDm9DLTlNxH4CUO0A1kc0jYAVGJ3U1rcsUbgJer92w16IxqTCAgvk8YAZF69KluzwCvk73moQv0xxoR28R"
    "LiNIBswMX/cNGvKpdJ4AXqF3c3MqAk0v4/195LVgBMpPUhN4/M7fYvmjYWDG2IFieqU9EoZHIw3UvWArBE2AMg+m8T7x/v"
    "NkSPVwsQRr3YfJ1sEgFfglgIud/SuK9fBwP6j/vtDZHvqIhWOxtSJlSPJWYlJFrUKSIBcrN53N+W40+K6Hh7t71/IHqkak"
    "MMIdMBJDRHAvXbcBJBoZIqjdGKVlgEzkLwLQ/BRQlLoY4m9/DoYkVPAYTH/IgUG+6Ga0zxJMpcqwTCVDxUKuIB6zeb6xe3"
    "vxOUQ0sAvGKLlDhg2+YKKsl+El9dO7/xq2tMBi4zPCOMmotAi0giAcKqbQoFXfs11LKQYi4shUSF8WzcpIpmki6ywCpWTZ"
    "XXT089MyztEfeFxVxYUl/V0aiM5+dSICCV9RM3prT9rriydLquKo9QwZUhEmhVRyTKWPLxeH7leSFrnjcfjn2ZqBH3pa55"
    "sdVIoF0h04I7KLf7W6WGqnBrz+tBrKb1ZI1LuRJLXv2+Wb5SVz3ya8Vsmbr8dupKiOT1e/YR5XyZuEtkeTgTeThDgjFsTr"
    "9VPWEmA8XZuCx7lj2RcWwL+u0qKheShBXPCwV9PHvSrIztF2pKI62okJU0+tfd7rU/92KilRJGH1nUCmVAmsuXFZ2ys0Ux"
    "5fvKesHBFmIFPQ4IFm3na1/YPEmIIT0IHSRpX179nsrqdRJUvBLtCNpXNb+/tjx6KRV3By/R+2Z6d3U989JTN6DNnWbvLm"
    "3/5b8v+OXq/vNfWJwBnAGcAZwBnAGcAZwBfP4bZMTTKobH6fkAAAAASUVORK5CYII="
)
ICONS = [Icon(src=f"data:image/png;base64,{_PNG}", mimeType="image/png", sizes=["128x128"])]
