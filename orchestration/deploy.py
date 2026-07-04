from orchestration.flows import attendance_refresh_flow


def create_deployment():
    return attendance_refresh_flow.to_deployment(
        name="attendance-refresh-flow",
        work_pool_name="analytics-pool",
    )


def main():
    deployment = create_deployment()
    deployment.apply()
    print("Created deployment: attendance-refresh-flow/attendance-refresh-flow")


if __name__ == "__main__":
    main()
