import fetch_news as f
import product_recalls as pr


def test_relabel_notice():
    assert f.relabel_notice("DHS Warns Partners of Phishing Attempt", "Outbreak notice", "Alerts") == ("Scam and fraud", "Alerts")
    assert f.relabel_notice("State of Health Financing Globally 2026", "Outbreak notice", "Alerts") == ("", "News")
    assert f.relabel_notice("Measles case confirmed in Dane County", "Outbreak notice", "Alerts") == ("Outbreak notice", "Alerts")
    assert f.relabel_notice("Health officials warn of West Nile virus", "Early signal", "Alerts") == ("Early signal", "Alerts")


def test_recall_topic():
    assert pr.food_drug_topic("Gland Pharma recalls Phytonadione Injectable Emulsion, USP") == "Drugs and medical devices"
    assert pr.food_drug_topic("Company recalls cookie dough over listeria") == "Food"
    assert pr.food_drug_topic("Recall of ophthalmic solution") == "Drugs and medical devices"
