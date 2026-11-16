# stat386_final_project

### for the price data:
got to https://www.nps.gov/subjects/developer/api-documentation.htm#/feespasses/getFeesPasses

obtain an api key

enter price as the keyword for the api request

add it to the end of the url in the script:
    "NPS_Price_pass_dat.json":
        "https://developer.nps.gov/api/v1/feespasses?q=priceYOUR_API_KEY"

run this in your terminal: 
    uv sync
    export NPS_API_KEY="YOUR_OWN_KEY"