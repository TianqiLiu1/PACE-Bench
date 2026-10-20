from dataclasses import dataclass, field
from enum import Enum

class Scope(str, Enum):
    BASE = "base"
    ADD_OR_EXTRA = "addOrExtra"
    ALL = "all"
    NONE = "none"

@dataclass
class QueryParams:
    urgeClaimType: str = "none"
    directSendType: str = "none"
    urgeUseType: str = "none"
    onlyUrgeUseAvailable: bool = False

@dataclass
class DecisionConfig:
    queryNormalCc: bool = False
    queryNormalCcParams: QueryParams = field(default_factory=QueryParams)
    activityId: str | None = None

class BenefitService:
    def renderNew(self, request):
        return {"couponList": [{"code": "base-benefit", "usable": True, "claimed": False}],
                "subCouponList": [{"code": "additional-benefit", "usable": False, "claimed": True}],
                "request": request}

class AbstractHandler:
    def applyQueryNormalCcPostFilter(self, result, params):
        filtered = {k: list(result[k]) for k in ("couponList", "subCouponList")}
        for kind, records in filtered.items():
            category = "base" if kind == "couponList" else "addOrExtra"
            for scope in (params.urgeClaimType, params.urgeUseType):
                if scope not in ("none", "all", category):
                    records = []
            if params.onlyUrgeUseAvailable:
                records = [item for item in records if item["usable"]]
            filtered[kind] = records
        return filtered

class DefaultHandler(AbstractHandler):
    def handleForQueryNormalCc(self, context, params):
        filtered = self.applyQueryNormalCcPostFilter(context["queryNormalCcResult"], params)
        return [dict(item, category="base") for item in filtered["couponList"]] + [
            dict(item, category="addOrExtra") for item in filtered["subCouponList"]]

    def handleLegacy(self, context):
        return list(context["legacyResult"])

    def handleDeliveryAction(self, context, params):
        output = list(context["renderModuleVO"])
        if context["queryNormalCcResult"] is not None:
            output.extend(self.handleForQueryNormalCc(context, params))
        else:
            output.extend(self.handleLegacy(context))
        return output

class LandingHandler(DefaultHandler):
    def handleForQueryNormalCc(self, context, params):
        records = super().handleForQueryNormalCc(context, params)
        return [dict(item, action="use" if item["claimed"] else "claim") for item in records]

class DiscoveryFirstHandler(DefaultHandler):
    def handleForQueryNormalCc(self, context, params):
        return super().handleForQueryNormalCc(context, params)

class DiscoverySecondHandler(DefaultHandler):
    def handleForQueryNormalCc(self, context, params):
        records = super().handleForQueryNormalCc(context, params)
        allowed = context.get("benefitCodes")
        selected = [item for item in records if item["usable"] and
                    (not allowed or item["code"] in allowed)]
        unique = {item["code"]: item for item in selected}
        return sorted(unique.values(), key=lambda item: item["code"])

class DeliveryEntry:
    def __init__(self, service):
        self.service = service

    def queryNormalCc(self, params, activityId=None):
        request = {"bizType": "normal_cc", "activityId": activityId, "extendParams": {}}
        if params.directSendType in ("base", "all"):
            request["extendParams"]["compensateType"] = "direct"
        if params.directSendType in ("addOrExtra", "all"):
            request["extendParams"]["compensateSubType"] = "directExtra"
        return self.service.renderNew(request)

    def renderXfqDeliveryData(self, config, handler):
        context = {"renderModuleVO": [{"code": "supplemental-benefit", "usable": True}],
                   "legacyResult": [], "queryNormalCcResult": None}
        if config.queryNormalCc:
            context["queryNormalCcResult"] = self.queryNormalCc(config.queryNormalCcParams, config.activityId)
        else:
            context["legacyResult"] = [{"code": "legacy-benefit", "usable": True}]
        return handler.handleDeliveryAction(context, config.queryNormalCcParams)
