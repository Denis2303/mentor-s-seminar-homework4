from extract_to_minio import main as extract_main
from process_data import main as process_main
from train_model import main as train_main


if __name__ == "__main__":
    extract_main()
    process_main()
    train_main()
