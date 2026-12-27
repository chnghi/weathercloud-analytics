"""Kiem ke va lap ke hoach don dep AWS an toan (mac dinh read-only / dry-run)."""

from __future__ import annotations

import argparse
import json
from typing import Any

TAI_KHOAN_MAC_DINH = "975049902909"
REGION_MAC_DINH = "us-east-1"
TIEN_TO_DU_AN = "weathercloud-"
ALLOWLIST_LOAI_TAI_NGUYEN = frozenset(
    {
        "s3_bucket",
        "s3_object",
        "lambda",
        "step_functions",
        "eventbridge_rule",
        "eventbridge_bus",
        "sqs_queue",
        "sns_topic",
        "cloudwatch_alarm",
        "cloudwatch_dashboard",
        "log_group",
        "glue_database",
        "glue_job",
        "athena_workgroup",
        "cloudformation_stack",
        "secrets_manager",
    }
)


def kiem_tra_pham_vi_an_toan(
    account_id: str,
    region: str,
    resource_name: str,
    resource_type: str,
    expected_account: str = TAI_KHOAN_MAC_DINH,
    expected_region: str = REGION_MAC_DINH,
    required_prefix: str = TIEN_TO_DU_AN,
) -> None:
    """Chan moi thao tac neu sai account, sai region, sai prefix hoac ngoai allowlist."""
    if account_id != expected_account:
        raise ValueError(f"Tu choi: sai AWS Account ({account_id} != {expected_account})")
    if region != expected_region:
        raise ValueError(f"Tu choi: sai AWS Region ({region} != {expected_region})")
    if resource_type not in ALLOWLIST_LOAI_TAI_NGUYEN:
        raise ValueError(f"Tu choi: loai tai nguyen ngoai allowlist ({resource_type})")

    ten_chuan = resource_name.lower()
    if resource_type == "log_group":
        hop_le = ("weathercloud" in ten_chuan) or (ten_chuan == "/aws-glue/jobs/logs-v2") or (ten_chuan == "/aws-glue/jobs/error")
    elif resource_type == "secrets_manager":
        hop_le = ten_chuan.startswith("weathercloud/")
    elif resource_type == "cloudwatch_dashboard":
        hop_le = ten_chuan.startswith("weathercloud-")
    else:
        hop_le = ten_chuan.startswith(required_prefix)

    if not hop_le:
        raise ValueError(f"Tu choi: tai nguyen '{resource_name}' khong thuoc prefix '{required_prefix}'")


def lap_ke_hoach_don_dep(
    account_id: str,
    region: str,
    resources: list[dict[str, Any]],
    dry_run: bool = True,
) -> dict[str, Any]:
    """Phan loai tai nguyen giu lai / xoa sau bao ve / xoa tam 8F-B (mac dinh dry-run)."""
    ke_hoach: list[dict[str, Any]] = []
    for res in resources:
        r_name = str(res["name"])
        r_type = str(res["type"])
        kiem_tra_pham_vi_an_toan(account_id, region, r_name, r_type)

        is_temp_8f = r_name.startswith("weathercloud-test-8f-")
        managed_by = res.get("managed_by", "manual")
        if is_temp_8f:
            action = "DELETE_AFTER_8F_APPROVAL"
        elif res.get("keep_until_defense", True):
            action = "KEEP_UNTIL_DEFENSE_COMPLETE"
        else:
            action = "DELETE_AFTER_DEFENSE"

        ke_hoach.append(
            {
                "name": r_name,
                "type": r_type,
                "managed_by": managed_by,
                "planned_action": action,
                "executed": False if dry_run else True,
            }
        )

    return {
        "account_id": account_id,
        "region": region,
        "dry_run": dry_run,
        "defense_cleanup_status": "CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE",
        "total_checked": len(ke_hoach),
        "temp_8f_count": sum(1 for x in ke_hoach if x["planned_action"] == "DELETE_AFTER_8F_APPROVAL"),
        "keep_count": sum(1 for x in ke_hoach if x["planned_action"] == "KEEP_UNTIL_DEFENSE_COMPLETE"),
        "items": ke_hoach,
    }


def thu_thap_inventory_tu_aws(profile: str = "learnerlab", region: str = REGION_MAC_DINH) -> dict[str, Any]:
    """Doc danh sach tai nguyen AWS read-only qua boto3."""
    import boto3  # noqa: PLC0415

    session = boto3.Session(profile_name=profile, region_name=region)
    sts = session.client("sts").get_caller_identity()
    account_id = sts["Account"]
    items: list[dict[str, Any]] = []

    for b in session.client("s3").list_buckets().get("Buckets", []):
        if b["Name"].startswith(TIEN_TO_DU_AN):
            items.append({"name": b["Name"], "type": "s3_bucket", "managed_by": "manual"})
    for fn in session.client("lambda").list_functions().get("Functions", []):
        if fn["FunctionName"].startswith(TIEN_TO_DU_AN):
            items.append({"name": fn["FunctionName"], "type": "lambda", "managed_by": "cfn_or_manual"})
    for sm in session.client("stepfunctions").list_state_machines().get("stateMachines", []):
        if sm["name"].startswith(TIEN_TO_DU_AN):
            items.append({"name": sm["name"], "type": "step_functions", "managed_by": "weathercloud-tuan3"})
    for rule in session.client("events").list_rules(NamePrefix=TIEN_TO_DU_AN).get("Rules", []):
        items.append({"name": rule["Name"], "type": "eventbridge_rule", "managed_by": "weathercloud-tuan3"})
    for q in session.client("sqs").list_queues(QueueNamePrefix=TIEN_TO_DU_AN).get("QueueUrls", []):
        items.append({"name": q.split("/")[-1], "type": "sqs_queue", "managed_by": "cfn_or_manual"})
    for st in session.client("cloudformation").describe_stacks().get("Stacks", []):
        if st["StackName"].startswith(TIEN_TO_DU_AN):
            items.append({"name": st["StackName"], "type": "cloudformation_stack", "managed_by": "cloudformation"})

    return lap_ke_hoach_don_dep(account_id, region, items, dry_run=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Kiem ke va lap ke hoach don dep AWS (dry-run).")
    parser.add_argument("--profile", default="learnerlab")
    parser.add_argument("--region", default=REGION_MAC_DINH)
    args = parser.parse_args()
    res = thu_thap_inventory_tu_aws(args.profile, args.region)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
